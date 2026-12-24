# Student Notes CI/CD

A small Flask and PostgreSQL app with a Jenkins pipeline that runs on every push.

1. **Code Linting**: flake8 for Python, hadolint for the Dockerfiles
2. **Code Build**: installs the dependencies, compiles and packages the app
3. **Containerized Deployment**: runs the app and its database in two containers
4. **Containerized Selenium Testing**: runs browser tests from a third container
5. **Email Notification**: sends the result with `report.xml` attached

| Path | Contents |
| --- | --- |
| `app/` | Application and its Dockerfile |
| `tests/selenium/` | Selenium tests and their Dockerfile |
| `Jenkinsfile` | The pipeline |
| `jenkins/` | Jenkins settings and plugin list |
