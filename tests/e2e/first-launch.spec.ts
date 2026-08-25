import { test, expect } from "@playwright/test";

test("first launch asks for API", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText(/Which API do you want/i)).toBeVisible();
});
