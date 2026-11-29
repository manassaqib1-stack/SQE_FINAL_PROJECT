"""Creates configured Selenium WebDriver instances.

Selenium Manager (bundled with Selenium 4.6+) downloads a matching driver
automatically, so nothing has to be installed by hand.  Two optional
environment variables help on unusual machines:

* ``BROWSER_BINARY`` - path to the browser executable
* ``DRIVER_PATH``    - path to chromedriver / geckodriver / msedgedriver
"""
import os

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.firefox.service import Service as FirefoxService

WINDOW_SIZE = (1366, 900)
SUPPORTED_BROWSERS = ("chrome", "firefox", "edge")


def create_driver(browser="chrome", headless=True):
    browser = browser.lower()
    binary = os.getenv("BROWSER_BINARY")
    driver_path = os.getenv("DRIVER_PATH")

    if browser in ("chrome", "edge"):
        options = ChromeOptions() if browser == "chrome" else EdgeOptions()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument(f"--window-size={WINDOW_SIZE[0]},{WINDOW_SIZE[1]}")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.page_load_strategy = "eager"
        options.unhandled_prompt_behavior = "ignore"  # tests answer confirm()/alert() dialogs themselves
        if binary:
            options.binary_location = binary
        if browser == "chrome":
            service = ChromeService(executable_path=driver_path) if driver_path else ChromeService()
            driver = webdriver.Chrome(options=options, service=service)
        else:
            service = EdgeService(executable_path=driver_path) if driver_path else EdgeService()
            driver = webdriver.Edge(options=options, service=service)
    elif browser == "firefox":
        options = FirefoxOptions()
        if headless:
            options.add_argument("-headless")
        options.page_load_strategy = "eager"
        options.unhandled_prompt_behavior = "ignore"  # tests answer confirm()/alert() dialogs themselves
        if binary:
            options.binary_location = binary
        service = FirefoxService(executable_path=driver_path) if driver_path else FirefoxService()
        driver = webdriver.Firefox(options=options, service=service)
    else:
        raise ValueError(f"Unsupported browser '{browser}'. Choose one of {SUPPORTED_BROWSERS}.")

    driver.set_window_size(*WINDOW_SIZE)
    driver.implicitly_wait(0)  # explicit waits only - never mix the two
    return driver
