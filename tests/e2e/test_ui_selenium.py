"""Selenium UI test. Skipped automatically when Chrome/selenium are unavailable."""
import threading, time, socket
import pytest
import uvicorn
from app.main import create_app

selenium = pytest.importorskip("selenium")
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

@pytest.fixture(scope="module")
def server():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    srv = uvicorn.Server(uvicorn.Config(create_app(), port=port, log_level="error"))
    threading.Thread(target=srv.run, daemon=True).start()
    while not srv.started: time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    srv.should_exit = True

@pytest.fixture
def driver():
    opts = webdriver.ChromeOptions()
    for a in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage"): opts.add_argument(a)
    try:
        d = webdriver.Chrome(options=opts)
    except Exception as e:
        pytest.skip(f"Chrome not available: {e}")
    yield d
    d.quit()

def test_add_member_shows_in_list(server, driver):
    driver.get(server)
    driver.find_element(By.ID, "name").send_keys("Rafi")
    driver.find_element(By.ID, "room").send_keys("B-204")
    driver.find_element(By.ID, "phone").send_keys("01712345678")
    driver.find_element(By.ID, "add").click()
    WebDriverWait(driver, 5).until(lambda d: "Rafi - Room B-204" in d.find_element(By.ID, "members").text)

def test_invalid_phone_shows_error(server, driver):
    driver.get(server)
    driver.find_element(By.ID, "name").send_keys("X"); driver.find_element(By.ID, "room").send_keys("1")
    driver.find_element(By.ID, "phone").send_keys("12"); driver.find_element(By.ID, "add").click()
    WebDriverWait(driver, 5).until(lambda d: "Error" in d.find_element(By.ID, "msg").text)
