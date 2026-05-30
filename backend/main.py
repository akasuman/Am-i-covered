from fastapi import FastAPI

# Create the core web server application instance
app = FastAPI()

# Create a "health-check" route to verify the server is working
@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "message": "The Am I Covered backend is running perfectly!"
    }