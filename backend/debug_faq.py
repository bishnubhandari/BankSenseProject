from app.services.crawler_service import PlaywrightCrawler
import logging
import asyncio
from playwright.async_api import async_playwright

async def debug_faq():
    print("--- Debugging FAQ Page ---")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Chrome/120.0.0.0 Safari/537.36"
        )
        page = await context.new_page()
        
        url = "https://jbbl.com.np/faq"
        print(f"Visiting {url}...")
        
        await page.goto(url, timeout=30000, wait_until="domcontentloaded")
        await page.wait_for_timeout(3000) 
        
        # Dump HTML
        with open("debug_faq.html", "w") as f:
            f.write(await page.content())
        print("Content saved to debug_faq.html")
            
        await browser.close()

if __name__ == "__main__":
    asyncio.run(debug_faq())
