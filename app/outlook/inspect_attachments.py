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
        print(f"Loaded: {emails.count()} emails")

        for i in range(emails.count()):
            print(i, emails.nth(i).get_attribute("aria-label"))

        print("\nOpening email 5...")
        emails.nth(4).click()
        page.wait_for_timeout(2000)

        print("\nElements containing 'attachment' or file-like text:\n")

        elements = page.locator("body *")

        for i in range(elements.count()):
            el = elements.nth(i)

            try:
                text = el.inner_text().strip()
            except:
                continue

            aria = el.get_attribute("aria-label")
            title = el.get_attribute("title")

            combined = " ".join(
                x for x in [text, aria, title] if x
            ).lower()

            if (
                "attachment" in combined
                or "pièce jointe" in combined
                or ".pdf" in combined
                or ".docx" in combined
                or ".xlsx" in combined
                or ".pptx" in combined
            ):
                print({
                    "tag": el.evaluate("(e) => e.tagName"),
                    "text": text[:150],
                    "aria": aria,
                    "title": title,
                    "role": el.get_attribute("role")
                })

        input("\nPress ENTER to close...")
        context.close()


if __name__ == "__main__":
    main()
