from playwright.sync_api import sync_playwright


def main():
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            "data/browser_profile",
            headless=False
        )

        page = context.pages[0] if context.pages else context.new_page()

        page.goto("https://outlook.office.com/mail/")
        page.wait_for_timeout(5000)

        emails = page.locator('[role="option"][aria-label]')

        print("Email elements found:", emails.count())

        # Open the first email
        first_email = emails.nth(0)
        print("\nOpening first email...")
        first_email.click()

        page.wait_for_timeout(3000)

        print("\nURL:", page.url)
        print("TITLE:", page.title())

        print("\nPAGE TEXT:")
        print(page.locator("body").inner_text()[:5000])

        input("Press Enter to close...")

        context.close()


if __name__ == "__main__":
    main()