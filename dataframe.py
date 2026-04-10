import json
import pandas as pd
import os

from scraper import Scraper, Item
from model import get_score, get_colour

def save_df(df, filename):
    # Save DataFrame to CSV file (exclude index for cleaner output)
    df.to_csv(f"{filename}.csv", index=False)
    print(f"DataFrame saved to {filename}.csv")

def load_df(filename):
    df = pd.read_csv(filename)

    # Enforce consistent column order/names
    df.columns = ["brand", "size", "condition", "category", "price"]

    # Ensure "price" is numeric
    df["price"] = pd.to_numeric(df["price"], errors="coerce")

    return df

def count_uniques(df):
    columns = ["brand", "size", "condition", "category", "price"]
    unique_counts = {}

    # Count unique values for each column
    for col in columns:
        unique_counts[col] = df[col].nunique()

    return unique_counts

def encode(df):
    columns = ["brand", "size", "condition", "category"]
    df_encoded = pd.DataFrame()
    encoders = {}

    for col in columns:
        # Create normalized encoding: values mapped into (0, 1]
        uniques = sorted(df[col].unique())
        num_categories = len(uniques)
        mapping = {val: (i + 1) / num_categories for i, val in enumerate(uniques)}

        encoders[col] = mapping
        df_encoded[col + "_enc"] = df[col].map(mapping)

    return df_encoded, encoders

def save_encoder(encoders):
    # Save mappings as JSON for later use
    with open("encoder/encoder.json", "w") as f:
        json.dump(encoders, f, indent=4)

def create_training_database(filename="database/fashion_database.csv", start_page=1, end_page=1, item_count=50):
    # Store all new items for this run
    all_rows = []  

    # Load existing database if it exists
    if os.path.exists(filename):
        df_existing = pd.read_csv(filename)
        print(f"Loaded existing database with {len(df_existing)} items.")
    else:
        # If no database exists, create an empty DataFrame with the right columns
        df_existing = pd.DataFrame(columns=["brand", "size", "condition", "category", "price"])
        print("No existing database found. Creating a new one.")

    print(f"Scraping items from page {start_page} to {end_page}...")
    for page in range(start_page, end_page + 1):
        # Initialize a scraper for each page
        scraper = Scraper()
        
        # Get a list of item URLs from this page
        items = scraper.get_items(page, item_count)
        
        # Close the scraper to avoid leaving browser sessions open
        scraper.quit()
        print(f"Page {page}: {len(items)} items loaded.")

        # Extract details for each item
        for item in items:
            current_item = Item(item)
            if current_item.get_info():
                # Map the scraped data into a structured dictionary
                row = {
                    "brand": current_item.data[0][0],
                    "size": current_item.data[0][1],
                    "condition": current_item.data[0][2],
                    "category": current_item.data[0][3],
                    "price": current_item.data[1]
                }
                all_rows.append(row)

        print(f"Page {page}: finished")

    # Save data to CSV
    if all_rows:
        # Create DataFrame from newly scraped items
        df_new = pd.DataFrame(all_rows)

        # Clean up price column (remove "£" and convert to float)
        df_new["price"] = df_new["price"].replace("£", "", regex=True).astype(float)

        # Append new data to the existing database
        df_combined = pd.concat([df_existing, df_new], ignore_index=True)

        # Save combined database
        df_combined.to_csv(filename, index=False)
        print(f"Added {len(df_new)} new items. Database saved to {filename}. Total items: {len(df_combined)}")
    else:
        print("No new items to add. Database unchanged.")

def count_brands(filename="database/fashion_database.csv"):
    # Load database
    df = pd.read_csv(filename)
    
    # Count unique values in the 'brand' column
    num_brands = df["brand"].nunique()
    print(f"Number of unique brands: {num_brands}")
    return num_brands


def create_frontend_database(filename="database/frontend_data.csv", start_page=1, end_page=1, item_count=50):
    # Store all new items for this run
    all_rows = []

    # Check if an existing database file exists and is not empty
    if os.path.exists(filename):
        try:
            # Try to read the existing CSV
            df_existing = pd.read_csv(filename)
            print(f"Loaded existing frontend database with {len(df_existing)} items.")
        except (pd.errors.EmptyDataError, pd.errors.ParserError):
            # If file is empty or corrupted, recreate it
            print(f"Existing file '{filename}' is empty or invalid. Recreating a new one.")
            df_existing = pd.DataFrame(columns=[
                "url", "brand", "size", "condition", "category",
                "price", "score", "colour_r", "colour_g", "colour_b", "image_links"
            ])
            df_existing.to_csv(filename, index=False, encoding="utf-8-sig")

    else:
        # If no file or empty file, create a new DataFrame with proper columns
        df_existing = pd.DataFrame(columns=[
            "url", "brand", "size", "condition", "category",
            "price", "score", "colour_r", "colour_g", "colour_b", "image_links"
        ])
        print("No existing or empty frontend database found. Creating a new one.")

    print(f"Scraping items from page {start_page} to {end_page}...")

    for page in range(start_page, end_page + 1):
        # Initialize a new Scraper for each page to prevent memory leaks
        scraper = Scraper()

        # Get list of item URLs for the current page
        items = scraper.get_items(page, item_count)

        # Close the scraper to avoid leaving browser sessions open
        scraper.quit()
        print(f"Page {page}: {len(items)} items loaded.")

        # Process each item URL to extract detailed data
        for item_url in items:
            current_item = Item(item_url)

            # Only proceed if valid item data is successfully extracted
            if current_item.get_info():
                try:
                    # Extract item attributes
                    brand = current_item.data[0][0]
                    size = current_item.data[0][1]
                    condition = current_item.data[0][2]
                    category = current_item.category

                    # Clean and convert price text to float
                    price_str = current_item.data[1].replace("£", "").strip()
                    price = float(price_str) if price_str.replace(".", "", 1).isdigit() else 0.0

                    # Compute deal score and colour coding
                    score = get_score(brand, size, condition, category[-1] if category else "", price)
                    colour = get_colour(score)

                    # Structure the collected and computed data into a dictionary
                    row = {
                        "url": item_url,
                        "brand": brand,
                        "size": size,
                        "condition": condition,
                        "category": json.dumps(current_item.category),  # store full list as JSON
                        "price": price,
                        "score": score,                     # Deal score stored alongside item (Test 3.3)
                        "colour_r": colour[0],
                        "colour_g": colour[1],
                        "colour_b": colour[2],               # Standardized colour coding (Test 3.4)
                        "image_links": json.dumps(current_item.image_urls)
                    }

                    # Add the row to the temporary collection
                    all_rows.append(row)

                except Exception as e:
                    print(f"Error processing item {item_url}: {e}")

        print(f"Page {page}: finished")

    # Save all collected data to the CSV
    if all_rows:
        # Create a DataFrame from the new scraped items
        df_new = pd.DataFrame(all_rows)

        # Combine existing and new data, removing duplicates by URL
        df_combined = pd.concat([df_existing, df_new], ignore_index=True).drop_duplicates(subset=["url"])

        # Save combined data to the CSV file
        df_combined.to_csv(filename, index=False, encoding="utf-8-sig")
        print(f"Added {len(df_new)} new items. Database saved to {filename}. Total items: {len(df_combined)}")
    else:
        print("No new items to add. Database unchanged.")
