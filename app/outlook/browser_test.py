from playwright.sync_api import sync_playwright


def main():
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            "data/browser_profile",
            headless=False
        )

        page = context.pages[0] if context.pages else context.new_page()

        page.goto("https://outlook.office.com")

        print("Outlook opened.")
        print("Log in if Microsoft asks you to.")

        page.wait_for_timeout(60000)

        context.close()


if __name__ == "__main__":
    main()