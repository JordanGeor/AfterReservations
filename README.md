
# AfterReservations

A mobile reservation and business management application designed to simplify daily operations for hospitality and entertainment businesses.

## Overview

AfterReservations provides a centralized platform for managing reservations, customers, staff, venue positions, and daily operations through a dedicated Android application.

The application combines a mobile interface with a REST API and a cloud-based database.

## Key Features

- Reservation creation, editing, and cancellation
- Reservation search and management
- Customer check-in management
- Daily reservation history
- Venue position and capacity management
- User account management
- Role-based access control
- PIN-based authentication
- JWT-based session authentication
- Centralized cloud database
- Dark-themed user interface

## User Roles

The application supports three distinct user roles:

| Role | Description |
| --- | --- |
| Administrator | Business configuration and user management |
| Staff | Reservation management and daily operations |
| Reception | Reservation monitoring and customer check-in |

## Technology Stack

| Component | Technology |
| --- | --- |
| Programming Language | Python |
| Mobile Framework | Kivy |
| Backend Framework | FastAPI |
| Database | Firebase Cloud Firestore |
| Authentication | JWT, bcrypt |
| API Communication | REST API, HTTPS |
| Backend Hosting | Render |
| Android Packaging | Buildozer |
| CI/CD | GitHub Actions |
| Version Control | Git & GitHub |

## System Architecture

The application follows a client-server architecture.

​```
Android Application
    Python / Kivy
          |
          | HTTPS / REST API
          |
    FastAPI Backend
          |
          |
 Firebase Cloud Firestore
​```

The mobile application communicates with the backend through a REST API. The backend handles authentication, authorization, business logic, and database operations.

## Security

The application implements:

- JWT-based authentication
- bcrypt PIN hashing
- Server-side role-based authorization
- Environment-based credential management
- Input validation
- HTTPS communication
- Basic login attempt protection

Security improvements and further testing remain ongoing.

## Supported Platform

- Android
- ARM64 architecture

## Project Status

The application is under active development.

The source code is publicly available for portfolio presentation and technical reference.

## License

AfterReservations is proprietary software.

Copyright © 2026 Iordanis Georgiadis.
All rights reserved.

Public availability of the source code does not constitute an open-source license.

Unauthorized use, reproduction, modification, distribution, or commercial exploitation is prohibited, subject to applicable law and GitHub's Terms of Service.

Third-party components remain subject to their respective licenses.

See the [LICENSE](LICENSE) file for further information.

## Author

**Iordanis Georgiadis**

Software Developer | Informatics Graduate

[GitHub Profile](https://github.com/JordanGeor)
