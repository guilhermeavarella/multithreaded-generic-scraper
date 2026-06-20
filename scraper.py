'''
Generic Scraper - A simple, multithreaded, flexible data web scraper that can be configured via a YAML file to extract data from multiple websites to a CSV file.

Check the README for usage info and EXAMPLE.yaml for settings reference.
''' 


import argparse
import csv
import yaml
import re
import sys
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

_print_lock = threading.Lock()

# Default config
WORKERS = 8
DELAY = 0.5
TIMEOUT = 10

# Reads and applies the custom settings
def load_config(settings_path: str) -> dict:
    global WORKERS, DELAY, TIMEOUT
    try:
        with open(settings_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
            WORKERS = config.get("workers", WORKERS)
            DELAY = config.get("delay", DELAY)
            TIMEOUT = config.get("timeout", TIMEOUT)
            return config
    except Exception as e:
        print(f"Error loading settings: {e}")
        return {}

# Extracts the values of a single field within the scope
def extract_field(scope: BeautifulSoup, field: dict) -> Any:
    
    selector = field.get("selector")
    field_type = field.get("type", "text") # text, phone, email, href, src
    multiple = field.get("multiple", False)

    elements = scope.select(selector) if multiple else [scope.select_one(selector)]
    elements = [e for e in elements if e is not None]
    
    if not elements and multiple:
        return []
    elif not elements:
        return None
    
    field_values = []
    for el in elements:
        if field_type == "text":
            value = el.get_text(strip=True)
        elif field_type == "phone":
            value = re.sub(r"\D", "", el.get_text())
        elif field_type == "email":
            value = re.search(r"[\w\.-]+@[\w\.-]+", el.get_text())
            value = value.group(0) if value else None
        elif field_type == "href":
            value = el.get("href")
        elif field_type == "src":
            value = el.get("src")
        else:
            value = el.get_text(strip=True)
        
        if value:
            field_values.append(value)
            
    return field_values

# Extracts all the field values within the scope
def extract_entry(scope: BeautifulSoup, fields: list) -> dict:
    return {field["name"]: extract_field(scope, field) for field in fields}

# Scrapes a single page based on the URL
def scrape_page(url: str, fields: list) -> dict:
    try:
        time.sleep(DELAY)
        
        with _print_lock:   # Log
            print(f"Scraping {url}...")
        
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        response.raise_for_status()
        scope = BeautifulSoup(response.text, "html.parser")
        
        with _print_lock:   # Log
            print(f"Scraped {url} successfully.")
            
        return extract_entry(scope, fields)
    except Exception as e:
        with _print_lock:
            print(f"Error scraping {url}: {e}")
        return None
    
# Scrapes multiple pages in parallel and collects the results
def scrape_pages(urls: list, fields: list) -> list:
    results = []
    with ThreadPoolExecutor(max_workers=WORKERS) as executor:
        future_to_url = {executor.submit(scrape_page, url, fields): url for url in urls}
        for future in as_completed(future_to_url):
            url = future_to_url[future]
            try:
                result = future.result()
                if result:
                    results.append(result)
            except Exception as e:
                with _print_lock:
                    print(f"Error scraping {url}: {e}")
    return results

# Cleans the results by converting list values to comma-separated values for the CSV output
def clean_results(results: list) -> list:
    for result in results:
        for key, value in result.items():
            if isinstance(value, list):
                result[key] = ", ".join(value)
    return results

# Saves the data to the CSV file
def save_to_csv(data: list, output_file: str, fields: list):
    if not data:
        print("No data to save.")
        return
    
    fieldnames = [field["name"] for field in fields]
    
    with open(output_file, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        for row in data:
            writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(description="Generic Scraper")
    parser.add_argument("settings", help="Path to the YAML settings file")
    args = parser.parse_args()
    
    config = load_config(args.settings)
    urls = config.get("urls", [])
    fields = config.get("fields", [])
    output_file = config.get("output_file", "output.csv")
    
    if not urls or not fields:
        print("URLs and fields must be defined in the settings. Check EXAMPLE.yaml for reference.")
        sys.exit(1)
    
    results = clean_results(scrape_pages(urls, fields))
    save_to_csv(results, output_file, fields)

if __name__ == "__main__":
    main()