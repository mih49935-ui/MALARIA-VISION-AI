const { test, expect } = require('@playwright/test');

test.setTimeout(180000);

async function register(page, request, label) {
  const email = `${label}-${Date.now()}-${Math.random().toString(16).slice(2)}@example.com`;
  const password = 'REDACTED_HISTORICAL_TEST_PASSWORD';
  const response = await request.post('http://127.0.0.1:8000/api/auth/register', { data: { full_name: label, email, password } });
  expect(response.status()).toBe(200);
  const data = await response.json();
  await page.addInitScript(({ token, email }) => {
    localStorage.setItem('malaria_ai_token', token);
    localStorage.setItem('malaria_ai_demo_account', JSON.stringify({ name: 'Patient Test', email }));
  }, { token: data.access_token, email });
  await page.goto('http://127.0.0.1:8000');
  return { email, password };
}

async function openPatients(page) {
  await page.getByRole('button', { name: 'Quản lý bệnh nhân', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Quản lý hồ sơ bệnh nhân', level: 1 })).toBeVisible();
}

async function fillRequired(page, code, name) {
  await page.getByRole('button', { name: /Thêm bệnh nhân/i }).click();
  await expect(page.getByRole('heading', { name: 'Thêm bệnh nhân', level: 2 })).toBeVisible();
  const codeInput = page.locator('.patient-form-grid label').filter({ hasText: 'Mã bệnh nhân' }).locator('input');
  if (code !== null) await codeInput.fill(code);
  await page.locator('.patient-form-grid label').filter({ hasText: 'Họ và tên' }).locator('input').fill(name);
}

for (const viewport of [
  { name:'desktop', width:1440, height:900 },
  { name:'tablet', width:768, height:1024 },
  { name:'mobile', width:390, height:844 },
]) {
  test(`patients full flow ${viewport.name}`, async ({ page, request }) => {
    await page.setViewportSize({ width: viewport.width, height: viewport.height });
    await register(page, request, `Step10${viewport.name}`);
    await openPatients(page);

    await fillRequired(page, null, `Benh nhan tu sinh ${viewport.name}`);
    await page.locator('.patient-form-grid label').filter({ hasText: 'Ngày sinh' }).locator('input').fill('1990-05-10');
    await page.locator('.patient-form-grid label').filter({ hasText: 'Giới tính' }).locator('select').selectOption('Nam');
    await page.getByRole('button', { name: 'Lưu hồ sơ', exact: true }).click();
    await expect(page.getByText(/Thêm hồ sơ thành công:/)).toBeVisible({ timeout: 30000 });

    await page.getByPlaceholder('Tìm mã, tên hoặc số điện thoại').press('Enter');
    await expect(page.getByText(`Benh nhan tu sinh ${viewport.name}`, { exact: true }).first()).toBeVisible({ timeout: 30000 });

    const generatedRow = page.locator('.patient-table tbody tr').filter({ hasText: `Benh nhan tu sinh ${viewport.name}` });
    await expect(generatedRow).toContainText('1990-05-10');
    await generatedRow.getByTitle('Xem chi tiết').click();
    await expect(page.getByText('Tổng phân tích:', { exact:false })).toBeVisible();
    await page.getByRole('button', { name:'Chỉnh sửa hồ sơ', exact:true }).click();

    const manualCode = `BN-MANUAL-${viewport.name.toUpperCase()}-${Date.now()}`;
    await page.locator('.patient-form-grid label').filter({ hasText:'Mã bệnh nhân' }).locator('input').fill(manualCode);
    await page.locator('.patient-form-grid label').filter({ hasText:'Họ và tên' }).locator('input').fill(`Benh nhan da sua ${viewport.name}`);
    await page.getByRole('button', { name:'Lưu hồ sơ', exact:true }).click();
    await expect(page.getByText(/Cập nhật hồ sơ thành công/)).toBeVisible({ timeout:30000 });

    await page.getByPlaceholder('Tìm mã, tên hoặc số điện thoại').fill(manualCode);
    await page.getByPlaceholder('Tìm mã, tên hoặc số điện thoại').press('Enter');
    await expect(page.getByText(manualCode, { exact:true }).first()).toBeVisible({ timeout:30000 });

    await page.getByTitle('Lưu trữ').click();
    await page.locator('button.patient-danger').filter({ hasText:'Lưu trữ' }).click();
    await expect(page.locator('.patient-status.archived').first()).toBeVisible({timeout:30000});

    await page.getByTitle('Khôi phục').click();
    await expect(page.locator('.patient-status.active').first()).toBeVisible({timeout:30000});

    await page.evaluate(() => document.documentElement.setAttribute('data-theme','dark'));
    await page.screenshot({ path:`step10-${viewport.name}-dark.png`, fullPage:true });
    await page.evaluate(() => document.documentElement.setAttribute('data-theme','light'));

    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(overflow).toBeLessThanOrEqual(0);
  });
}
