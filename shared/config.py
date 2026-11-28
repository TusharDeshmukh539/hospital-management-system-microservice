from pydantic_settings import BaseSettings, SettingsConfigDict
 
 
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
 
    # one database per service
    AUTH_DATABASE_URL: str = ""
    DOCTOR_DATABASE_URL: str = ""
    PATIENT_DATABASE_URL: str = ""
    SCHEDULE_DATABASE_URL: str = ""
    APPOINTMENT_DATABASE_URL: str = ""
 
    # service addresses
    AUTH_SERVICE_URL: str = "http://localhost:8001"
    DOCTOR_SERVICE_URL: str = "http://localhost:8002"
    PATIENT_SERVICE_URL: str = "http://localhost:8003"
    SCHEDULE_SERVICE_URL: str = "http://localhost:8004"
    APPOINTMENT_SERVICE_URL: str = "http://localhost:8005"
 
    JWT_SECRET_KEY: str
    INTERNAL_API_KEY: str  # service to service secret
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    BCRYPT_ROUNDS: int = 12
    START_SERVICES: bool = True  # gateway starts all services
    CORS_ORIGINS: str = "http://localhost:3000"
    CANCELLATION_CUTOFF_HOURS: int = 2
    LOGIN_MAX_ATTEMPTS: int = 5  # max failed logins
    LOGIN_WINDOW_SECONDS: int = 300  # within this window

    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    SMTP_STARTTLS: bool = True

 
settings = Settings()