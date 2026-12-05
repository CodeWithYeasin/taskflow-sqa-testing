"""Page Objects for the Selenium suite. Taskflow's UI has no data-testid attributes, so locators
use form actions, input names, button text and aria-labels read from frontend/src/routes (commit 62d13ef)."""
import time
from urllib.parse import urlparse

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from helpers import UI_URL


class BasePage:
    def __init__(self, driver: WebDriver):
        self.driver = driver

    def wait(self, timeout: int = 10) -> WebDriverWait:
        return WebDriverWait(self.driver, timeout)

    def open(self, path: str):
        self.driver.get(f"{UI_URL}{path}")
        return self

    def wait_hydrated(self, quiet: float = 0.8, timeout: float = 10.0):
        """Wait until readyState is complete and no new resources have loaded for `quiet` seconds.
        Taskflow's forms are client-side (onsubmit handler); before SvelteKit hydrates, a submit
        is a native GET that reloads the page. The app has no 'hydrated' marker, so we watch the
        resource count instead of using a fixed sleep."""
        end = time.monotonic() + timeout
        last, stable_since = -1, time.monotonic()
        while time.monotonic() < end:
            n = self.driver.execute_script(
                "return document.readyState === 'complete' ? performance.getEntriesByType('resource').length : -1")
            if n != last:
                last, stable_since = n, time.monotonic()
            elif n >= 0 and time.monotonic() - stable_since >= quiet:
                return
            time.sleep(0.1)

    @property
    def path(self) -> str:
        return urlparse(self.driver.current_url).path

    def wait_for_path(self, path: str):
        self.wait().until(lambda d: urlparse(d.current_url).path == path, f"expected path {path}, at {self.path}")

    def visible(self, by, locator):
        return self.wait().until(EC.visibility_of_element_located((by, locator)))

    def click(self, by, locator):
        self.wait().until(EC.element_to_be_clickable((by, locator))).click()

    def accept_confirm(self):
        self.wait().until(EC.alert_is_present()).accept()

    # header (layout)
    def logout(self):
        self.click(By.XPATH, "//button[normalize-space()='Log out']")


class LoginPage(BasePage):
    def login(self, email: str, password: str):
        self.open("/login")
        self.wait_hydrated()
        self.visible(By.CSS_SELECTOR, "input[type=email]").send_keys(email)
        self.driver.find_element(By.CSS_SELECTOR, "input[type=password]").send_keys(password)
        self.click(By.CSS_SELECTOR, "form button[type=submit]")
        return self

    def error_text(self) -> str:
        return self.visible(By.CSS_SELECTOR, "form p.text-red-700").text


class RegisterPage(BasePage):
    def fill(self, email: str, password: str):
        self.open("/register")
        self.wait_hydrated()
        self.visible(By.CSS_SELECTOR, "input[type=email]").send_keys(email)
        self.driver.find_element(By.CSS_SELECTOR, "input[type=password]").send_keys(password)
        return self

    def submit(self):
        self.click(By.CSS_SELECTOR, "form button[type=submit]")

    def password_is_valid(self) -> bool:
        return self.driver.execute_script(
            "return document.querySelector('input[type=password]').checkValidity()")


class WorkspacesPage(BasePage):
    def create(self, name: str):
        self.click(By.XPATH, "//button[normalize-space()='New workspace']")
        self.visible(By.CSS_SELECTOR, "input[name=name]").send_keys(name)
        self.click(By.CSS_SELECTOR, "form button[type=submit]")
        return self

    def link(self, name: str):
        return self.visible(By.XPATH, f"//a[starts-with(@href,'/workspaces/')][.//p[normalize-space()='{name}']]")

    def open_workspace(self, name: str):
        self.link(name).click()
        return self

    def open_tasks(self):
        self.click(By.CSS_SELECTOR, "a[href$='/tasks']")
        return self


class TasksPage(BasePage):
    def create(self, title: str):
        self.click(By.XPATH, "//button[normalize-space()='New task']")
        self.visible(By.CSS_SELECTOR, "form[action='?/create'] input[name=title]").send_keys(title)
        self.click(By.CSS_SELECTOR, "form[action='?/create'] button[type=submit]")
        return self

    def task_link(self, title: str):
        return self.visible(By.XPATH, f"//a[contains(@href,'/tasks/')][normalize-space()='{title}']")

    def open_task(self, title: str):
        self.task_link(title).click()
        return self


class TaskDetailPage(BasePage):
    def add_comment(self, text: str):
        self.visible(By.CSS_SELECTOR, "form[action='?/addComment'] textarea[name=body]").send_keys(text)
        self.click(By.CSS_SELECTOR, "form[action='?/addComment'] button[type=submit]")
        return self

    def comment_visible(self, text: str):
        return self.visible(By.XPATH, f"//p[contains(@class,'whitespace-pre-wrap')][normalize-space()='{text}']")
