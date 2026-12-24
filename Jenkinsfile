// CI/CD pipeline for Student Notes
pipeline {
    agent any

    triggers {
        // Start a build when the GitHub webhook reports a push
        githubPush()
    }

    options {
        skipDefaultCheckout()
        disableConcurrentBuilds()
        timestamps()
        timeout(time: 20, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '15'))
    }

    environment {
        WEB_IMAGE    = 'notes-cicd-web'
        TEST_IMAGE   = 'notes-cicd-selenium'
        NETWORK      = 'notes-cicd'
        APP_PORT     = '8082'
        MAIL_TO      = 'student@notes-cicd.local'
    }

    stages {
        stage('Code Linting') {
            steps {
                // Fetch the source code from GitHub
                checkout scm
                sh 'rm -rf reports build && mkdir -p reports/lint reports/selenium build'
                script {
                    int python = 0
                    docker.image('python:3.13-slim').inside('-e HOME=/tmp') {
                        python = sh(returnStatus: true, script: '''
                            python -m venv .venv
                            .venv/bin/pip install --quiet --disable-pip-version-check flake8==7.5.0
                            .venv/bin/flake8 --tee --output-file=reports/lint/flake8.txt app tests
                        ''')
                    }
                    int dockerfiles = sh(returnStatus: true, script: '''
                        docker run --rm -v "$WORKSPACE:/src:ro" -w /src hadolint/hadolint:v2.14.0 \
                            hadolint --format json app/Dockerfile tests/selenium/Dockerfile \
                            > reports/lint/hadolint.json
                    ''')
                    // Publish the findings on the build page
                    recordIssues(
                        enabledForFailure: true,
                        tools: [
                            flake8(pattern: 'reports/lint/flake8.txt'),
                            hadoLint(pattern: 'reports/lint/hadolint.json')
                        ]
                    )
                    if (python != 0 || dockerfiles != 0) {
                        error 'Linting found problems. See the reports on the build page.'
                    }
                }
            }
        }

        stage('Code Build') {
            steps {
                script {
                    docker.image('python:3.13-slim').inside('-e HOME=/tmp') {
                        sh '''
                            .venv/bin/pip install --quiet --disable-pip-version-check -r app/requirements.txt
                            .venv/bin/pip check
                            .venv/bin/python -m compileall -q app
                            cd app && ../.venv/bin/python -c "import app; print('Application loads')"
                        '''
                    }
                }
                sh 'tar --exclude=__pycache__ -czf build/notes-app-$BUILD_NUMBER.tar.gz app'
                archiveArtifacts artifacts: 'build/*.tar.gz', fingerprint: true
            }
        }

        stage('Containerized Deployment') {
            steps {
                script {
                    def web = docker.build("${WEB_IMAGE}:${BUILD_NUMBER}", 'app')

                    sh 'docker network inspect $NETWORK >/dev/null 2>&1 || docker network create $NETWORK'

                    // "-e NAME" without a value passes the variable on without printing it
                    withCredentials([usernamePassword(credentialsId: 'notes-db',
                            usernameVariable: 'POSTGRES_USER',
                            passwordVariable: 'POSTGRES_PASSWORD')]) {

                        // The database keeps running between builds, so notes are not lost
                        if (sh(returnStatus: true, script: 'docker start notes-db 2>/dev/null') != 0) {
                            docker.image('postgres:17-alpine').run('--name notes-db ' +
                                "--network ${NETWORK} --restart unless-stopped " +
                                '-v notes-cicd-data:/var/lib/postgresql/data ' +
                                '-e POSTGRES_DB=notes -e POSTGRES_USER -e POSTGRES_PASSWORD')
                        }

                        // Replace the previous version of the application
                        sh 'docker rm -f notes-web 2>/dev/null || true'
                        web.run('--name notes-web ' +
                            "--network ${NETWORK} --restart unless-stopped " +
                            "-p ${APP_PORT}:5000 -e APP_VERSION=${BUILD_NUMBER} -e DB_HOST=notes-db " +
                            '-e POSTGRES_DB=notes -e POSTGRES_USER -e POSTGRES_PASSWORD')
                    }
                }
                // /health succeeds only if the application can also reach its database
                sh '''
                    for i in $(seq 1 30); do
                        if curl -fsS "http://localhost:$APP_PORT/health"; then exit 0; fi
                        sleep 2
                    done
                    echo "The application did not become healthy"
                    docker logs --tail 50 notes-web
                    exit 1
                '''
                sh 'docker ps --filter network=$NETWORK'
            }
        }

        stage('Containerized Selenium Testing') {
            steps {
                script {
                    docker.build("${TEST_IMAGE}:${BUILD_NUMBER}", 'tests/selenium')
                }
                // Run as the Jenkins user, so Jenkins can read and delete the report
                sh '''
                    docker run --rm --network $NETWORK --shm-size=1g \
                        --user "$(id -u):$(id -g)" \
                        -e BASE_URL=http://notes-web:5000 \
                        -v "$WORKSPACE/reports/selenium:/reports" \
                        $TEST_IMAGE:$BUILD_NUMBER
                '''
            }
        }
    }

    // Stage 5: this part runs after every build, whether it passed or failed
    post {
        always {
            script {
                // If the build stopped before the tests, write a report that says so
                if (!fileExists('reports/selenium/report.xml')) {
                    writeFile file: 'reports/selenium/report.xml', text: '''<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite name="selenium" tests="1" skipped="1" failures="0" errors="0">
<testcase classname="pipeline" name="selenium_tests_not_run"><skipped message="The pipeline stopped before the Selenium tests"/></testcase>
</testsuite></testsuites>
'''
                }
            }
            junit 'reports/selenium/report.xml'
            archiveArtifacts artifacts: 'reports/**/*'

            emailext(
                to: "${MAIL_TO}",
                subject: "Jenkins: ${JOB_NAME} build #${BUILD_NUMBER} - ${currentBuild.currentResult}",
                mimeType: 'text/html',
                body: """<h2>Student Notes pipeline: ${currentBuild.currentResult}</h2>
                    <p><b>Build number:</b> ${BUILD_NUMBER}<br>
                    <b>Status:</b> ${currentBuild.currentResult}<br>
                    <b>Duration:</b> ${currentBuild.durationString.replace(' and counting', '')}<br>
                    <b>Build URL:</b> <a href="${BUILD_URL}">${BUILD_URL}</a></p>
                    <p>The Selenium test report (report.xml) is attached.</p>""",
                attachmentsPattern: 'reports/selenium/report.xml'
            )

            // Save disk space: once this build has made a new image, remove the older ones
            sh '''
                for image in $WEB_IMAGE $TEST_IMAGE; do
                    docker image inspect "$image:$BUILD_NUMBER" >/dev/null 2>&1 || continue
                    docker images "$image" --format '{{.Repository}}:{{.Tag}}' \
                        | grep -v ":$BUILD_NUMBER$" | xargs -r docker rmi || true
                done
            '''
        }
    }
}
