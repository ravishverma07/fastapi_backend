# Easy Round UP

### Make sure you have access to everything you need

Check if you have access to the following. In case of problems please reach out immediately
to your supervisor:

[GitLab](https://gitlab.com/director12/easyrent) for merge requests and code reviews.

[Jira]() to track your work.(no board yet)

[Sentry](https://sentry.io/) to follow up on errors.(limited access ignore for now)

### Install tools for local development

[Pyenv](https://github.com/pyenv/pyenv) to have appropriate Python available (3.11.3 recommended).

[Poetry](https://github.com/python-poetry/poetry) to manage Python virtual environments.

[Docker](https://www.docker.com/products/docker-desktop) for setting up containers.

[PyCharm](https://www.jetbrains.com/pycharm/) for code editing (Download the Professional version).
or
[VS Code](https://code.visualstudio.com/download) for code editing.


### Configure local environment

#### Setup virtualenv for the project

Go to `easyrent/src` and create a virtual environment:

Install all the dependencies:
```bash
$ poetry install --no-root -v
```

Enter the virtual environment shell:
```bash
$ poetry shell
```

Install formatting scripts:
```bash
$ poetry run pre-commit install
```

### Make sure everything is working

## Check if pre-commit hooks are configured correctly:
```bash
$ poetry run pre-commit run -a
```

### Run the following command to build and up the docker conatiners(docker not configred yet ignore this)
- docker compose up --build

### Run fastAPI swagger on browser
- http://127.0.0.1:8000/docs

## Docker logs
docker logs easy-round-up
