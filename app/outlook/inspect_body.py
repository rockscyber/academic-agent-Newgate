from playwright.sync_api import sync_playwright


with sync_playwright() as p:
    context = p.chromium.launch_persistent_context(
        "data/browser_profile",
        headless=False
    )

    page = context.pages[0] if context.pages else context.new_page()

    page.goto("https://outlook.office.com/mail/")
    page.wait_for_timeout(5000)

    emails = page.locator('[role="option"][aria-label]')
    emails.nth(1).click()
    page.wait_for_timeout(2000)

    body = page.locator('[role="document"][aria-label="Message body"]')

    print("BODY FOUND:", body.count())
    print("TEXT LENGTH:", len(body.inner_text()))
    print("CLASS:", body.get_attribute("class"))

    input("\nPress Enter to close...")

    context.close()
