# ExtraaLearn — Lead Conversion Prediction

End-to-end machine learning project for identifying prospective customers with a high probability of converting into paying customers.

## Project Overview

- Exploratory Data Analysis
- Data preprocessing
- Random Forest and AdaBoost classification
- Hyperparameter optimization
- Model evaluation and serialization
- Flask REST API
- Streamlit frontend
- Docker containerization

## Selected Model

Tuned Random Forest Classifier.

## Technology Stack

Python, Pandas, NumPy, Scikit-learn, Flask, Streamlit, Joblib, Docker and GitHub Codespaces.

## Running the Application

```bash
docker compose up --build -d
```

## Services

- Frontend: http://localhost:8501
- Backend: http://localhost:7860
- Health check: http://localhost:7860/health

## Project Structure

- `backend/`: REST API and serialized model.
- `frontend/`: interactive lead-scoring application.
- `docker-compose.yml`: container orchestration.

## Purpose

Academic project focused on machine learning, lead prioritization and model deployment.
