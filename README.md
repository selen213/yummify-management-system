# Yummify 🍽️

A full-stack restaurant delivery and management system built with PostgreSQL, Python, and Streamlit.

This project implements a fully normalized relational database system for managing customers, dishes, orders, ratings, analytics, and restaurant operations.

Developed as part of the Database Systems course at the Technion.

---

## Overview

Yummify is a database-driven restaurant management platform that supports:

- Customer management
- Order processing
- Dish management
- Customer ratings
- Revenue analytics
- Recommendation systems
- Streamlit visualization dashboard

The system was designed with strong emphasis on:

- Database normalization
- Referential integrity
- SQL optimization
- Modular architecture
- Advanced SQL querying
- Data consistency
- Scalability

---

## Features

### Core Features

- Customer CRUD operations
- Order management system
- Dish inventory management
- Customer-dish rating system
- Order tracking
- Dynamic pricing support
- Historical price preservation

### Advanced Database Features

- Fully normalized relational schema
- Composite primary keys
- Foreign keys with `ON DELETE CASCADE`
- SQL Views
- Recursive CTEs
- Aggregations and analytics
- Advanced recommendation queries
- Constraint-based validation

### Analytics & Insights

- Top-rated dishes
- Lowest-rated dishes
- Total order profit calculations
- Monthly cumulative profits
- Customer spending analytics
- Dish recommendation engine
- Profitability analysis after price changes

### Frontend

- Interactive Streamlit dashboard
- Database visualization
- Order analytics display
- Customer statistics
- Dynamic table rendering

---

## Technologies

- Python
- PostgreSQL
- SQL
- Streamlit
- Psycopg2

---

## Database Architecture

The system includes:

### Tables

- `Customer`
- `Orders`
- `Dish`
- `OrderDish`
- `CustomerPlacedOrder`
- `CustomerRatingDish`

### Views

- `OrderTotPrice`
- `TopRatedDishesView`
- `LowestRatedDishesView`

The schema was designed to ensure:

- Data integrity
- Historical accuracy
- Minimal redundancy
- Efficient querying
- Scalable architecture

---

## Advanced SQL Concepts Used

- Recursive CTEs (`WITH RECURSIVE`)
- Aggregation functions
- Nested queries
- JOIN operations
- SQL Views
- Composite keys
- Cascading deletes
- Constraint validation
- Analytical queries

---

## Example Features

### Recommendation System

The system recommends dishes using recursive SQL logic based on:

- Similar customer ratings
- Transitive customer similarity
- Rating-based filtering

### Profitability Analysis

Tracks dishes whose price increases negatively impacted profitability using historical order data.

### Historical Price Tracking

Dish prices are stored inside orders to preserve accurate historical analytics even after future price changes.

---

## Streamlit Dashboard

The project also includes an interactive Streamlit application for:

- Visualizing database tables
- Managing customers/orders/dishes
- Viewing analytics
- Displaying order totals
- Monitoring spending statistics

Run with:

```bash id="s1"
streamlit run streamlit_app.py
