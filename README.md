# Underpriced-Clothing-Finder

A full stack web application that identifies underpriced second hand clothing using web scraping and machine learning.

## Overview

Finding good deals on secon -hand marketplaces is time- onsuming and inefficient due to the volume of listings and inconsistent pricing.

This project solves that by automatically scraping listings from platforms such as Vinted, Depop, and eBay, estimating a fair market price using a neural network, and ranking items based on how undervalued they are.

## Features

### Core Functionality
- Real-time web scraping using Selenium across multiple marketplaces  
- Automated item data extraction (price, brand, size, condition, images)  
- Neural network (PyTorch) to estimate fair market value  
- Deal scoring system (0–100) based on price vs predicted value  

### Frontend
- Flask based web application with clean UI  
- Search and filtering system (brand, size, condition, price)  
- Item pages with detailed product information  
- Colour coded deal score indicators  
- Direct redirection to original marketplace listings  

### Data & Processing
- Data cleaning and preprocessing pipeline  
- Encoding of categorical variables for ML model  
- Structured storage of listing data  
- Robust handling of missing or inconsistent data  

## Impact

- Automates a process that would take hours manually  
- Enables faster and more informed purchasing decisions  
- Helps users identify genuinely underpriced items instantly  

## Tech Stack

- **Backend:** Python, Flask  
- **Machine Learning:** PyTorch, NumPy  
- **Web Scraping:** Selenium, BeautifulSoup  
- **Frontend:** HTML, CSS  
- **Data Processing:** Pandas  
