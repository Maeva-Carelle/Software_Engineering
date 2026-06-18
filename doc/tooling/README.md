# Tools used in the project
The following lists the tools and frameworks, that are used in the project. 
- [Docker](https://docs.docker.com/get-started/overview/)    
  Docker is an open platform for developing, shipping, and running applications. Docker enables you to separate your applications from your infrastructure so you can deliver software quickly. With Docker, you can manage your infrastructure in the same ways you manage your applications. By taking advantage of Docker's methodologies for shipping, testing, and deploying code, you can significantly reduce the delay between writing code and running it in production.
- [Kubernetes](https://kubernetes.io/docs/concepts/overview/)    
  Kubernetes is an open-source platform for automating the deployment, scaling, and management of containerized applications. It helps ensure that applications continue to run as intended, even when individual containers fail or need to be replaced. Kubernetes can automatically restart containers, distribute workloads, and scale applications depending on demand. This makes it useful for running modern applications reliably in production environments.
- [FastAPI](https://fastapi.tiangolo.com/tutorial/)    
  FastAPI is a modern web framework for building APIs with Python. It is designed to be fast, easy to use, and based on standard Python type hints. FastAPI helps developers create reliable API endpoints with automatic data validation and clear error messages. It also generates interactive API documentation automatically, which makes testing and understanding the API much easier during development.
- [SQLAlchemy](https://docs.sqlalchemy.org/en/20/orm/quickstart.html)    
  SQLAlchemy is a SQL toolkit and Object-Relational Mapper for Python. It allows developers to work with databases using Python objects instead of writing every SQL query manually. SQLAlchemy helps structure database access in a clean and maintainable way while still offering flexibility and control. It supports many different database systems and is often used in larger Python applications.
- [FastAPI with SQLAlchemy](https://fastapi.tiangolo.com/tutorial/sql-databases/)    
  FastAPI with SQLAlchemy is a common combination for building database-driven web applications in Python. FastAPI handles the API layer, including incoming requests, responses, and validation. SQLAlchemy manages the communication with the database and provides a structured way to define and work with data models. Together, they allow developers to build APIs that can create, read, update, and delete data in a reliable and organized way. 
- [Alembic](https://alembic.sqlalchemy.org/en/latest/tutorial.html)    
  Alembic is a database migration tool designed to work with SQLAlchemy. It helps manage changes to the database structure, such as adding new tables, changing columns, or updating relationships. Alembic allows these changes to be tracked and applied step by step, similar to version control for database schemas. This is especially useful in team projects, where every developer needs to keep the database structure consistent.
- [Swagger UI](https://swagger.io/tools/swagger-ui/)    
  Swagger UI is a tool for displaying and testing APIs through an interactive web interface. It shows the available API endpoints, the required input data, and the possible responses in a clear and structured way. Developers can use Swagger UI to test API requests directly in the browser without needing an additional tool. In FastAPI, Swagger UI is generated automatically, which makes API development and testing more convenient.
- [Ruff](https://github.com/astral-sh/ruff)    
  An extremely fast Python linter and code formatter.

# GitLab CI/CD

The following is a collection of short hints on how to do the most essential things in a GitLab CI/CD pipeline:

- How to delay a job until another job is done: 
  - A job can be delayed until another job is done using stages or the "needs" keyword. Example:

```yaml
    deploy-prod:
      stage: deploy
      script:
        - echo "This job deploys something from the $CI_COMMIT_BRANCH branch."
      environment: production
    
    python-test-job:
      stage: deploy
      needs: [deploy-prod]
      image: python:latest
      script:
        - python -c "print('hello world')"
```

- How to change the image used in a task: 
  - The image used in a task can be changed using the "image" keyword. Example:

```yaml
    python-test-job:
      stage: deploy
      needs: [deploy-prod]
      image: python:latest
      script:
        - python -c "print('hello world')"
```

- How do you start a task manually:
  - A task can be started manually using the "manual" keyword. This creates a job with a play button in the GitLab pipeline. Example:

```yaml
    test-job1:
      stage: test
      script:
        - echo "This job tests something"
      when: manual
```

- The Script part of the config file - what is it good for?
  - The Script part of the config file contains the commands that the GitLab Runner executes
  

We discussed the three following questions with the tutor in the Open Lab. 
Normally the rules inside a job define when the task is run.

For Example, to run a task for every branch, the following rule can be used:

```yaml
rules:
  - if: $CI_COMMIT_BRANCH # branch pipelines
```

To run a task for every merge request, the following rule can be used:

```yaml
 rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event" # merge request pipelines
```

And to run a task for every commit to the main branch, the following rule can be used:

```yaml
  rules:
    - if: $CI_COMMIT_REF_NAME == $CI_DEFAULT_BRANCH  # main pipeline
```

After discussing it with the tutor, he confirmed that rules define when a task is run. 
But, he said that for this exercise, we should choose the stage where the rules fit best. 
Therefore, the following answers are based on the tutor's feedback.

- If I want a task to run for every branch I put it into the stage?? 
  - Commit Stage

- If I want a task to run for every merge request I put it into the stage ?? 
  - Acceptance Stage

- If I want a task to run for every commit to the main branch I put it into the stage ?? 
  - Release Stage

# Ruff

- What is the purpose of ruff?
  - Ruff is a Python linter and code formatter. 
  - It is a fast tool that checks Python code for errors and formatting.
  - It highlights semantic and stylistic problems

- What types of problems does it detect
  - Syntax errors,unused imports,unused variables,missing variables,overcomplicated code etc.

- Why should you use a tool like ruff in a serious project?
  - It improves code quality by catching mistakes and problems early, which saves time and money.
  - It simplifies code maintenance and helps teams follow the same coding rules.

## Run ruff on your local Computer

  It is very annoying (and takes a lot of time) to wait for the pipeline to check the syntax 
  of your code. To speed it up, you may run it locally like this:

### Configure PyCharm (only once)
- find out the name of your docker container containing ruff. Open the tab *services* in PyCharm and look at the container in the service called *web*. The the name should contain the string *1337_pizza_web_dev*.  
- select _Settings->Tools->External Tools_ 
- select the +-sign (new Tool)
- enter Name: *ruff-docker*
- enter Program: *docker*
- enter Arguments (replace the first parameter with the name of your container): 
    *exec -i NAMEOFYOURCONTAINER ruff check --exclude /opt/project/app/api/database/migrations/ /opt/project/app/api/ /opt/project/tests/*
- enter Working Directory: *\$ProjectFileDir\$*

If you like it convenient: Add a button for ruff to your toolbar!
- right click into the taskbar (e.g. on one of the git icons) and select *Customize ToolBar*
- select the +-sign and Add Action
- select External Tools->ruff-docker

### Run ruff on your project
  - Remember! You will always need to run the docker container called *1337_pizza_web_dev* of your project, to do this! 
    So start the docker container(s) locally by running your project
  - Now you may run ruff 
      - by clicking on the new icon in your toolbar or 
      - by selecting from the menu: Tools->External Tools->ruff-docker 

# GrayLog

- What is the purpose of GrayLog?
  - Graylog is used to collect, store, search and analyze log messages from the application. It helps to find errors and understand what happened in the system.

- What logging levels are available?
  - In python the following logging levels are available: notset, debug, info, warning, error, critical
  - In uvicorn the following logging levels are available: critical, error, warning, info, debug, trace

- What is the default logging level?
  - In Python the default logging level is: warning
  - In uvicorn the default logging level is: info
  - Furthermore a default level can be set in the project. In our case, we set the default logging level to debug in the main.py:
  ```python
  logging.basicConfig(format='%(asctime)s:%(levelname)s:%(message)s', level=logging.DEBUG)  # NOSONAR
  ```

- Give 3-4 examples for logging commands in Python:
  ```python
  Example 1:

  logging.info(
      'Order with id {} created for user with id {}.Order status is: {}'.format(
    order.id,
          order.user_id,
          order.order_status
      )
  )

  Example 2:

  logging.warning(
      'Deleting not possible. Order with id {} does not exist.'.format(
          order_id
      )
  )

  Example 3:

  logging.error(
      'Order could not be created, because user with id {} does not exist.'.format(order.user_id)
  )

  ```

# SonarQube

- What is the purpose of SonarQube?
  - SonarQube is a platform for code quality and security analysis. 
  - It reviews code to find bugs, security vulnerabilities, security hotspots, code smells, and architecture issues before the code is merged or released.


- What is the purpose of the quality rules of SonarQube?
  - Quality rules define what SonarQube checks in the code. When a rule is broken, SonarQube generates an issue.
  - In Multi-Quality Rule (MQR) mode, rules are categorized by software qualities: security, reliability, and maintainability.
  - In Standard Experience mode, there are four types of rules:
      - Code smell (maintainability domain)
      - Bug (reliability domain)
      - Vulnerability (security domain)
      - Security hotspot (security domain)


- What is the purpose of the quality gates of SonarQube?
  - The Quality gate checks, if the source code meets the minimum quality requirements which are defined for the project. 
  - The Quality Gate consists of several conditions that are evaluated after a code analysis and review. 
  - If the conditions are met or exceeded, it sets the status to Passed, otherwise to failed.

## Run SonarLint on your local Computer

It is very annoying (and takes a lot of time) to wait for the pipeline to run SonarQube. 
To speed it up, you may first run the linting part of SonarQube (SonarLint) locally like this:

### Configure PyCharm for SonarLint (only once)

- Open *Settings->Plugins*
- Choose *MarketPlace*
- Search for *SonarLint* and install the PlugIn

### Run SonarLint

- In the project view (usually to the left) you can run the SonarLint analysis by a right click on a file or a folder. 
  You will find the entry at the very bottom of the menu.
- To run it on all source code of your project select the folder called *app*

# VPN

The servers providing Graylog, SonarQube and your APIs are hidden behind the firewall of Hochschule Darmstadt.
From outside the university it can only be accessed when using a VPN.
https://its.h-da.io/stvpn-docs/de/ 