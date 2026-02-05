# 🎵 Dottify – MusicDB Inc

**Dottify** is a full-stack web application built with **Django** that allows artists to manage albums and songs, customers to explore music and interact with content, and employees to administer and analyse system data.

This project was developed as part of the **COM2042 – Web Applications Development** module at the **University of Surrey**, and demonstrates the design and implementation of a complete, secure, and test-driven Django web application.

## Project Overview

Dottify is designed as a music catalogue and management platform with multiple user roles and access levels:

* **Artists** can manage albums and songs
* **Customers** can browse music, create playlists, and leave comments and ratings
* **Employees** can view summary data and administer system resources

The application includes:

* A relational data model
* Secure authentication and authorisation
* RESTful API endpoints
* Server-rendered HTML views using Django templates
* Automated tests covering core functionality

## 🛠️ Tech Stack

* **Backend:** Django, Django REST Framework
* **Frontend:** Django Templates, Bootstrap
* **Database:** SQLite (development)
* **Authentication:** Django Auth + Permissions
* **Testing:** Django Test Framework
* **Version Control:** Git, GitLab

## Key Features

### Authentication & Authorisation

* User login using Django’s built-in authentication system
* Role-based permissions enforced at both model and view level
* Secure access using class-based views and mixins

### Music Management

* Artists can create and manage albums and songs
* Album index view displaying all albums with cover art
* Individual resource views for albums and related content

### RESTful API

* API endpoints exposing albums and related resources
* HTTP status codes and structured JSON responses
* Compatible with the provided sample data and tests

### HTML Views

* Fully server-rendered views using Django templating
* Clean, accessible UI styled with Bootstrap
* Valid HTML and reusable templates

### Testing & Code Quality

* Automated tests covering:
  * Models
  * Views
  * Routes
  * Authentication and authorisation
* PEP8-compliant codebase
* Localised strings and Django messages framework used

## Project Structure

The project was developed incrementally across multiple lab sheets, each building on the previous to form a single cohesive application:

* **Sheet A:** Data models and relationships
* **Sheet B:** API views and routing
* **Sheet C:** HTML views and templating
* **Sheet D:** Security, permissions, and user requirements
* **Sheet E:** Final checks and submission preparation

This mirrors a real-world development workflow where requirements evolve over time.

## Future Improvements

Potential extensions that could be added in the future include:

* User-generated playlists
* Advanced analytics dashboards for employees
* Pagination and search for large catalogues
* Deployment to a production environment
