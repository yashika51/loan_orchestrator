## Loan Orchestrator

A minimal loan application orchestrator where an application is processed through a configurable
pipeline of steps and ends in one of:
APPROVED | REJECTED | NEEDS_REVIEW.


## Tech Stack

The main tech stack for this project includes:
- Python
- FastAPI
- Pytest
- HuggingFace(for AI model analysis of applicant's loan reason)
- SQlite
- Docker
- React


## How To Run The Project

The whole application is dockerised so its easy to run it without worrying about dependencies.
Git clone the repository and run the following commands from root folder.


### Backend

- `docker compose up --build app` will build and run the backend server on port 8000.
- `docker compose exec app make black` will format the code using black.
- `docker compose exec app make test` will run the tests.


### Frontend

`docker compose up --build ui` will build and run the frontend server on port 8080.


## Example Backend Commands

Its easiest to test the routes via Swagger, just head over to `http://localhost:8000/docs` once the backend is running and you can test the routes from there.

![img.png](screenshots/img.png)

But for example, you can use curl to 

- Create an applicant like this:

```
curl -X POST http://localhost:8000/applications \
  -H "Content-Type: application/json" \
  -d '{
    "applicant_name": "Alice",
    "amount": 10000,
    "monthly_income": 4000,
    "declared_debts": 500,
    "country": "ES",
    "loan_purpose": "buy a family car"
  }'
 ```

- List all applications

``curl http://localhost:8000/applications
http :8000/applications
``

- Create a Pipeline

```
curl -X POST http://localhost:8000/pipelines \
  -H "Content-Type: application/json" \
  -d '{
    "name": "test_curl",
    "steps": [
      {"name": "dti_rule", "params": {"max_dti": 0.40}},
      {"name": "amount_policy", "params": {}},
      {"name": "sentiment_check", "params": {}},
      {"name": "risk_scoring", "params": {"approve_threshold": 45}}
    ],
    "terminal_rules": [
      {"kind": "any_failed", "config": {"steps": ["dti_rule","amount_policy"]}, "status": "REJECTED"},
      {"kind": "flag_equals", "config": {"step": "sentiment_check","key":"flagged","equals":true}, "status": "REJECTED"},
      {"kind": "score_le", "config": {"step":"risk_scoring","field":"risk","threshold":45}, "status": "APPROVED"}
    ]
  }'
```



## Frontend 

![img_1.png](screenshots/img_1.png)


![img_2.png](screenshots/img_2.png)

![img_3.png](screenshots/img_3.png)

![img.png](screenshots/img4.png)

## AI Use 

For this project, AI helped me mostly on the frontend part, where I used it to generate React components and
hooks. Once I came up with the architecture, stack and general flow,
overall development was sped up with AI assistance. A good example of how we can ship ideas to POCs and MVPs real quick given
we understand the requirements, know the tech stack and have a clear vision of the end product.  :) 

For the AI agent part, I decided to use a pre-trained sentiment analysis model from HuggingFace as it doesn't need
setting up any API keys like OpenAI, however I have added a few code blocks and placeholder for OpenAI should I want to switch to it in the future.