"""Page Objects for the Playwright suite (sync API). Locators use roles, labels and form actions,
which Playwright auto-waits on, so no explicit sleeps are needed."""
from playwright.sync_api import Page, expect

from helpers import UI_URL


class LoginPage:
    def __init__(self, page: Page):
        self.page = page

    def login(self, email: str, password: str, expect_success: bool = True):
        # The login form is handled by client-side JS. If it is submitted before SvelteKit has
        # hydrated, the browser does a native submit and the page just reloads at /login.
        # So: wait for the network to go idle first, and after the click wait for the redirect.
        self.page.goto(f"{UI_URL}/login", wait_until="networkidle")
        self.page.get_by_label("Email").fill(email)
        self.page.get_by_label("Password").fill(password)
        self.page.get_by_role("button", name="Log in").click()
        if expect_success:
            self.page.wait_for_url(f"{UI_URL}/workspaces")
        return self

    def expect_error(self, text: str):
        expect(self.page.locator("form p.text-red-700")).to_have_text(text)


class RegisterPage:
    def __init__(self, page: Page):
        self.page = page

    def register(self, email: str, password: str):
        self.page.goto(f"{UI_URL}/register", wait_until="networkidle")  # let SvelteKit hydrate first
        self.page.get_by_label("Email").fill(email)
        self.page.get_by_label("Password").fill(password)
        self.page.get_by_role("button", name="Create account").click()


class WorkspacesPage:
    def __init__(self, page: Page):
        self.page = page

    def open_workspace(self, name: str):
        self.page.get_by_role("link", name=name).click()

    def open_tasks(self):
        self.page.locator("a[href$='/tasks']").click()


class TasksPage:
    def __init__(self, page: Page):
        self.page = page

    def open(self, ws_id: str):
        self.page.goto(f"{UI_URL}/workspaces/{ws_id}/tasks")
        return self

    def create(self, title: str):
        self.page.get_by_role("button", name="New task").click()
        self.page.locator("form[action='?/create'] input[name=title]").fill(title)
        self.page.get_by_role("button", name="Create task").click()
        return self

    def task_link(self, title: str):
        return self.page.get_by_role("link", name=title, exact=True)

    def status_select(self):
        return self.page.locator("form[action='?/updateStatus'] select").first

    def delete_first_task(self):
        self.page.once("dialog", lambda d: d.accept())  # the UI asks confirm() before deleting
        self.page.get_by_label("Delete task").first.click()


class TaskDetailPage:
    def __init__(self, page: Page):
        self.page = page

    def edit_title(self, new_title: str):
        self.page.get_by_role("button", name="Edit", exact=True).first.click()
        self.page.locator("form[action='?/updateTask'] input[name=title]").fill(new_title)
        self.page.get_by_role("button", name="Save").click()

    def add_comment(self, text: str):
        self.page.get_by_placeholder("Add a comment…").fill(text)
        self.page.get_by_role("button", name="Post comment").click()

    def comment(self, text: str):
        return self.page.locator("p.whitespace-pre-wrap", has_text=text)

    def edit_comment(self, new_text: str):
        self.page.get_by_role("button", name="Edit", exact=True).last.click()
        box = self.page.locator("form[action='?/editComment'] textarea[name=body]")
        box.fill(new_text)
        self.page.locator("form[action='?/editComment']").get_by_role("button", name="Save").click()

    def delete_comment(self):
        self.page.once("dialog", lambda d: d.accept())
        self.page.get_by_label("Delete comment").first.click()
