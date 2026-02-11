#!/usr/bin/env python3
"""
Script to download all PDF files from the Epstein files repository using a real browser.
Handles JavaScript-based age verification through Selenium.
"""

import os
import time
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains

def create_verified_session():
    """Create a session by using a real browser to handle age verification"""
    
    # Configure Chrome options
    chrome_options = Options()
    chrome_options.add_argument('--headless')  # Run in headless mode
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--window-size=1920,1080')
    chrome_options.add_argument('--user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
    
    try:
        print("Starting browser for age verification...")
        driver = webdriver.Chrome(options=chrome_options)
        
        # Step 1: Visit the main page
        print("Step 1: Visiting main page...")
        driver.get("https://www.justice.gov/epstein/files/")
        time.sleep(3)
        
        # Step 2: Try to access a PDF to trigger age verification
        test_url = "https://www.justice.gov/epstein/files/DataSet%201/EFTA00000001.pdf"
        print(f"Step 2: Attempting to access {test_url}...")
        driver.get(test_url)
        time.sleep(3)
        
        # Step 3: Handle age verification if present
        current_url = driver.current_url
        print(f"Current URL after PDF attempt: {current_url}")
        
        if "age-verify" in current_url:
            print("Step 3: Age verification detected, handling it...")
            
            try:
                # Wait for the age verification buttons to appear
                wait = WebDriverWait(driver, 10)
                
                # Look for the "Yes" button
                yes_button = wait.until(
                    EC.element_to_be_clickable((By.ID, "age-button-yes"))
                )
                
                print("Found 'Yes' button, clicking...")
                
                # Use JavaScript to click the button (more reliable)
                driver.execute_script("arguments[0].click();", yes_button)
                
                print("Clicked 'Yes' button, waiting for redirect...")
                time.sleep(5)
                
                # Check if we were redirected back to the PDF
                final_url = driver.current_url
                print(f"Final URL after verification: {final_url}")
                
                # If we're still on age verification, try alternative approaches
                if "age-verify" in final_url:
                    print("Still on age verification page, trying alternative click...")
                    
                    # Try clicking with ActionChains
                    actions = ActionChains(driver)
                    actions.move_to_element(yes_button).click().perform()
                    time.sleep(3)
                    
                    final_url = driver.current_url
                    print(f"URL after alternative click: {final_url}")
                
                # Test if we can now access PDFs
                print("Testing PDF access after verification...")
                driver.get(test_url)
                time.sleep(3)
                
                # Check if we got a PDF
                page_source = driver.page_source
                if "%PDF" in page_source or driver.current_url.endswith('.pdf'):
                    print("SUCCESS! PDF access is now working!")
                else:
                    print("PDF access still blocked after verification")
                    
            except Exception as e:
                print(f"Error during age verification: {e}")
                print("Trying to proceed anyway...")
        
        # Get all cookies from the verified session
        cookies = driver.get_cookies()
        print(f"Retrieved {len(cookies)} cookies from browser session")
        
        # Create a requests session with the same cookies
        session = requests.Session()
        
        # Set headers to match the browser
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Referer': 'https://www.justice.gov/epstein/files/'
        })
        
        # Transfer cookies to requests session
        for cookie in cookies:
            try:
                session.cookies.set(cookie['name'], cookie['value'], domain=cookie.get('domain', '.justice.gov'))
            except Exception as e:
                print(f"Error setting cookie {cookie['name']}: {e}")
        
        # Test the session with a PDF request
        print("Testing requests session with PDF access...")
        test_response = session.get(test_url, timeout=10)
        
        if test_response.status_code == 200 and test_response.content.startswith(b'%PDF'):
            print("SUCCESS! Requests session can now download PDFs!")
            driver.quit()
            return session
        else:
            print(f"Requests session test failed: {test_response.status_code}")
            print(f"Content type: {test_response.headers.get('content-type', 'unknown')}")
            
            # Save the response for debugging
            debug_file = "/home/joapfel/projects/epstein-files/debug_response.html"
            with open(debug_file, 'w') as f:
                f.write(test_response.text)
            print(f"Debug response saved to {debug_file}")
        
        driver.quit()
        return session
        
    except Exception as e:
        print(f"Error creating browser session: {e}")
        if 'driver' in locals():
            driver.quit()
        return None

def download_pdf(session, dataset_num, file_number, base_dir):
    """Download a single PDF file"""
    # Create dataset-specific directory
    dataset_dir = os.path.join(base_dir, f"Dataset_{dataset_num}")
    os.makedirs(dataset_dir, exist_ok=True)
    
    url = f"https://www.justice.gov/epstein/files/DataSet%20{dataset_num}/EFTA{file_number:08d}.pdf"
    filename = f"EFTA{file_number:08d}.pdf"
    filepath = os.path.join(dataset_dir, filename)
    
    # Skip if file already exists and is a valid PDF
    if os.path.exists(filepath) and os.path.getsize(filepath) > 1000:
        try:
            with open(filepath, 'rb') as f:
                header = f.read(4)
                if header == b'%PDF':
                    print(f"Skipping {filename} (already exists and is valid PDF)")
                    return True
        except:
            pass
    
    try:
        print(f"Downloading {filename}...")
        response = session.get(url, timeout=30)
        
        if response.status_code == 200:
            content = response.content
            if len(content) > 1000 and content.startswith(b'%PDF'):
                with open(filepath, 'wb') as f:
                    f.write(content)
                print(f"Successfully downloaded {filename}")
                return True
            else:
                print(f"Failed to download {filename}: Got HTML instead of PDF")
                return False
        elif response.status_code == 404:
            print(f"File {filename} not found (404)")
            return False
        else:
            print(f"Failed to download {filename}: HTTP {response.status_code}")
            return False
            
    except Exception as e:
        print(f"Error downloading {filename}: {e}")
        return False

def main():
    """Main function to download all PDFs"""
    # Create base output directory
    base_dir = "/home/joapfel/projects/epstein-files/pdfs"
    os.makedirs(base_dir, exist_ok=True)
    
    # Create verified session
    session = create_verified_session()
    
    if not session:
        print("Failed to create verified session")
        return
    
    # Test with a few files first
    test_files = [
        (1, 1),   # Dataset 1, file 1
        (1, 7),   # Dataset 1, file 7
        (2, 3159), # Dataset 2, file 3159
    ]
    
    total_successful = 0
    
    print("Testing download with sample files...")
    
    for dataset_num, file_num in test_files:
        print(f"\n=== Testing Dataset {dataset_num}, File {file_num} ===")
        success = download_pdf(session, dataset_num, file_num, base_dir)
        
        if success:
            total_successful += 1
            print("SUCCESS!")
        else:
            print("FAILED")
        
        time.sleep(1)
    
    print(f"\n=== Test Complete ===")
    print(f"Successful downloads: {total_successful}/{len(test_files)}")
    
    if total_successful > 0:
        print("SUCCESS! Age verification is working.")
        print("Starting full download of all datasets...")
        download_all_files(session, base_dir)
    else:
        print("Age verification is still blocking access.")

def download_all_files(session, base_dir):
    """Download all files from all datasets"""
    # Define ranges for each dataset
    dataset_ranges = {
        1: (1, 3158),
        2: (3159, 3857),
        3: (3858, 5586),
        4: (5705, 8320),
        5: (8409, 8528),
        6: (8585, 8998),
        7: (9016, 9664),
        8: (9676, 39022),
        9: (39025, 1262728),
        10: (1262782, 1264397),
        11: (2205655, 2730262),
        12: (2730265, 2731812)
    }
    
    total_successful = 0
    
    for dataset, (start_num, end_num) in dataset_ranges.items():
        print(f"\n=== Processing Dataset {dataset} (files {start_num}-{end_num}) ===")
        consecutive_failures = 0
        dataset_successful = 0
        max_consecutive_failures = 50
        
        for file_num in range(start_num, end_num + 1):
            success = download_pdf(session, dataset, file_num, base_dir)
            
            if success:
                dataset_successful += 1
                total_successful += 1
                consecutive_failures = 0
            else:
                consecutive_failures += 1
                
            if consecutive_failures >= max_consecutive_failures:
                print(f"Stopping dataset {dataset} after {max_consecutive_failures} consecutive failures")
                break
                
            time.sleep(0.3)
        
        print(f"Dataset {dataset} complete: {dataset_successful} files downloaded")
    
    print(f"\n=== Download Complete ===")
    print(f"Total files downloaded: {total_successful}")

if __name__ == "__main__":
    main()
