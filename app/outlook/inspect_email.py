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

    print("\n===== CANDIDATE ELEMENTS =====\n")

    elements = page.locator("div,article,section,main,iframe")

    for i in range(elements.count()):
        el = elements.nth(i)

        try:
            if not el.is_visible():
                continue

            text = el.inner_text(timeout=500)

            if len(text) < 100:
                continue

            if len(text) > 50000:
                continue

            tag = el.evaluate("(e) => e.tagName")
            cls = el.get_attribute("class") or ""
            role = el.get_attribute("role") or ""
            aria = el.get_attribute("aria-label") or ""

            print(
                f"TAG={tag} | CLASS={cls[:150]} | "
                f"ROLE={role} | ARIA={aria} | TEXT_LENGTH={len(text)}"
            )

        except:
            pass

    input("\nPress Enter to close...")

    context.close()
