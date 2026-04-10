import time
import sys
import json

from bs4 import BeautifulSoup
import requests
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager


# load web driver
service = Service(executable_path="driver/chromedriver")

class Scraper:
    """A Class that scrapes second hand marketplaces to retreive links to items"""
    def __init__(self, headless=True):
        # Initialize Chrome options
        options = Options()
        if headless:
            # Newer Chrome requires this form of headless mode
            options.add_argument('--headless=new')
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument(
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36"
        )

        # Automatically installs and uses correct ChromeDriver for your version
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)


    def get_items(self, page, count):
        # load the correct webpage
        self.driver.get(f"https://www.vinted.co.uk/catalog?search_id=28478001995&catalog[]=5&page={page}&time=1763023266")

        time.sleep(5)
        # get all the links on the page
        links = self.driver.find_elements(By.TAG_NAME, "a")
        item_urls = set()
        url_count = 0
        # filter through all links to only get relevant item links
        
        for element in links:
            url = element.get_attribute("href")
            if "https://www.vinted.co.uk/items" in url:
                item_urls.add(url)
                url_count += 1
            
            if url_count >= count:
                break

        
        return list(item_urls)
    
    def quit(self):
        self.driver.quit()


class Item:
    """A class that extracts important item information from item links on Vinted (or similar sites)."""
    
    def __init__(self, url):
        # URL of the item page to scrape
        self.url = url
        
        # Headers to mimic a real browser request to avoid blocking
        self.headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36'}
        
        # Counter to track the number of attempts in case of rate-limiting
        self.attempts = 0
        self.data = [[], None]


    def wait_timeout(self):
        """Handles rate-limiting (HTTP 429) by waiting and retrying requests with exponential backoff."""
        i = 2
        r = requests.get(self.url, headers=self.headers)

        while r.status_code == 429:
            duration = i / 2  # Wait time in seconds before retrying
            time.sleep(duration)
            
            # Retry the request after waiting
            r = requests.get(self.url, headers=self.headers)
            print(f"Waited: {duration}s request: {r}")
            
            # Exponentially increase wait time for subsequent retries
            i **= 2

    def get_info(self):
        """Fetches item details like price, brand, quality, size, category, and images."""
        # Make initial request to the page
        r = requests.get(self.url, headers=self.headers)
        
        # Parse the HTML content using BeautifulSoup
        webpage = BeautifulSoup(r.text, "html.parser")
        if not webpage:
            return False

        # Extract item data from the HTML

        try: 
            price = webpage.find('div', class_="web_ui__Text__text web_ui__Text__title web_ui__Text__left ""web_ui__Text__clickable web_ui__Text__underline-none")

            brand = webpage.find('span', itemprop="name")
            quality = webpage.find("div", {"data-testid": "item-attributes-status"}).find_all("span")[1].get_text(strip=True)
            size = webpage.find("div", {"data-testid": "item-attributes-size"}).find_all("span")[1].get_text(strip=True)
            category = webpage.find_all('span', itemprop="title")

        except AttributeError:
            return False
            

        # Only continue if all necessary data points are found
        if price and brand and quality and size and category:
            self.image_urls = []

            # Retrieve images for frontend use
            images = webpage.find_all('img')

            for image in images:
                image_src = image.get('src')
                
                # Filter for item-specific images hosted on Vinted
                if image_src and image_src.startswith('https://images1.vinted.net/'):
                    self.image_urls.append(requests.compat.urljoin(self.url, image_src))

            # Remove last image (possibly irrelevant or placeholder)
            self.image_urls.pop()

            # Store item data in a structured format: [brand, size, quality, category], price
            self.data = [
                [brand.get_text(), size, quality, category[4].get_text()],
                price.get_text()
            ]

            self.category = [i.get_text() for i in category]

            return True  # Data successfully retrieved
        
        # If data is missing, likely due to rate limiting
        print("Rate Limited, item:", self.url)
        self.wait_timeout()  # Wait before retrying

        # Retry up to 5 times
        if self.attempts <= 5:
            self.attempts += 1
            return self.get_info()