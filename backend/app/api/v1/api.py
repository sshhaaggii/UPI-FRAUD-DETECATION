from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth,
    users,
    transactions,
    reviews,
    dashboard,
    models,
    audit,
    risk_engine,
    alerts,
    analytics,
    simulator,
    ml
)

api_router = APIRouter()

# Core production endpoints
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["User Administration"])
api_router.include_router(transactions.router, prefix="/transactions", tags=["Transactions"])
api_router.include_router(reviews.router, prefix="/reviews", tags=["Analyst Reviews"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard Summary"])
api_router.include_router(models.router, prefix="/models", tags=["Machine Learning Models"])
api_router.include_router(audit.router, prefix="/audit", tags=["Audit Trail"])

# Supporting risk engine, analytics, and simulation endpoints
api_router.include_router(risk_engine.router, prefix="/risk-engine", tags=["Risk Engine & Rules"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["Fraud Alerts"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics & Reporting"])
api_router.include_router(simulator.router, prefix="/simulator", tags=["Batch Simulator"])
api_router.include_router(ml.router, prefix="/ml", tags=["ML Predictions"])
