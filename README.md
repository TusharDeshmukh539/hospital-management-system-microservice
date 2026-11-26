# Hospital Appointment Management System

## Introduction

The Hospital Appointment Management System is a distributed healthcare platform built using FastAPI and a Microservices Architecture. The system manages user authentication, doctor management, patient records, appointment scheduling, and consultation history through independently deployable services.

Each business domain is separated into its own service with an independent database, ensuring loose coupling, scalability, maintainability, and fault isolation.

---

## Architecture Overview

The application follows a microservices-based architecture consisting of five independent services behind a centralized API Gateway.

```text
Client Applications
        |
        v
+-------------------+
|    API Gateway    |
|      :8000        |
+---------+---------+
          |
  -------------------------
  |    |    |    |       |
  v    v    v    v       v

Auth Service          :8001
Doctor Service        :8002
Patient Service       :8003
Schedule Service      :8004
Appointment Service   :8005
```

Each service:

- Runs as an independent FastAPI application.
- Has its own dedicated PostgreSQL database.
- Owns and manages its own data.
- Communicates with other services through HTTP APIs.
- Can be deployed, scaled, and maintained independently.

---

## Microservices

### 1. Authentication Service

Responsible for:

- User registration
- User authentication
- JWT token generation
- Role-based authorization
- User activation and deactivation
- Audit logging

Database Ownership:

- Users
- Audit Logs

---

### 2. Doctor Service

Responsible for:

- Doctor profile management
- Specialization management
- Doctor search operations
- Doctor information retrieval

Database Ownership:

- Doctors
- Specialities

---

### 3. Patient Service

Responsible for:

- Patient profile creation
- Patient profile updates
- Patient information management

Database Ownership:

- Patients

---

### 4. Schedule Service

Responsible for:

- Doctor availability management
- Slot generation
- Slot blocking and unblocking
- Available slot discovery

Database Ownership:

- Availability Templates
- Appointment Slots

---

### 5. Appointment Service

Responsible for:

- Appointment booking
- Appointment rescheduling
- Appointment cancellation
- Consultation records
- Appointment history

Database Ownership:

- Appointments
- Consultations

---

## API Gateway

The API Gateway serves as the single entry point for all client requests.

Responsibilities include:

- Request routing
- JWT authentication validation
- User context propagation
- Service discovery
- Request forwarding
- Error handling

Clients never communicate directly with microservices. All requests pass through the gateway.

---

## Service Communication

Services communicate with one another using HTTP-based internal APIs.

Example workflow:

```text
Patient Books Appointment

Patient
   |
   v
Gateway
   |
   v
Appointment Service
   |
   +-----> Schedule Service
   |         Validate Slot
   |
   +-----> Doctor Service
   |         Fetch Doctor Details
   |
   +-----> Auth Service
             Record Audit Log
```

This approach ensures that each service remains independent while still collaborating to complete business operations.

---

## Database Design

The system follows the Database Per Service pattern.

```text
Auth Service ----------> auth_db

Doctor Service --------> doctor_db

Patient Service -------> patient_db

Schedule Service ------> schedule_db

Appointment Service ---> appointment_db
```

Key principles:

- No shared databases.
- No cross-service foreign keys.
- Data ownership belongs exclusively to the service that manages it.
- Services access external data only through APIs.

---

## Security

Security is implemented using JWT-based authentication.

Authentication Flow:

```text
User Login
    |
    v
Auth Service
    |
    v
JWT Token Generated
    |
    v
Gateway Validation
    |
    v
Authorized Service Access
```

Role-based access control is enforced throughout the system.

Supported roles include:

- Admin
- Doctor
- Patient

---

## Request Lifecycle

```text
Client Request
      |
      v
API Gateway
      |
      v
JWT Validation
      |
      v
Route Resolution
      |
      v
Target Service
      |
      v
Database Operation
      |
      v
Response
      |
      v
Client
```

---

## Project Structure

```text
hospital-management/
│
├── gateway/
│   ├── main.py
│   └── supervisor.py
│
├── shared/
│   ├── config/
│   ├── security/
│   ├── dependencies/
│   ├── client/
│   ├── pagination/
│   ├── models/
│   └── utilities/
│
├── services/
│   │
│   ├── auth_service/
│   ├── doctor_service/
│   ├── patient_service/
│   ├── schedule_service/
│   └── appointment_service/
│
├── scripts/
│
├── tests/
│
├── requirements.txt
├── .env
└── README.md
```

Each service follows a layered architecture:

```text
service_name/
│
├── app/
│   ├── models/
│   ├── schemas/
│   ├── repositories/
│   ├── services/
│   ├── routes/
│   └── database.py
│
├── alembic/
├── alembic.ini
└── main.py
```

---

## Key Architectural Features

- Microservices Architecture
- API Gateway Pattern
- Database Per Service Pattern
- JWT Authentication
- Role-Based Access Control (RBAC)
- HTTP-Based Service Communication
- Independent Service Deployment
- Independent Database Ownership
- Audit Logging
- Scalable and Maintainable Design

---

## Conclusion

The Hospital Appointment Management System demonstrates a real-world microservices implementation using FastAPI. By separating business domains into independently deployable services and introducing an API Gateway for centralized access, the platform achieves scalability, maintainability, security, and clear service ownership while supporting core healthcare operations such as user management, doctor scheduling, patient records, and appointment management.