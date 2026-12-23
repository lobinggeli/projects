"""Checks before publishing (FORMAT.md): 1440, 1024 and 390 px, light and dark; no JS error, no horizontal
overflow, a sommaire link lands just below the bar, every pin opens its sheet. Screenshots go to <trip>/checks/.

Runs with the system python3 (Playwright is installed there):  python3 ce_check.py <preview.html> <out_dir>
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

SIZES = [(1440, 900), (1024, 800), (390, 844)]


def main(page_path, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    url = 'file://' + os.path.abspath(page_path)
    report, ok = [], True
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h in SIZES:
            for scheme in ('light', 'dark'):
                ctx = b.new_context(viewport={'width': w, 'height': h}, color_scheme=scheme, device_scale_factor=1)
                pg = ctx.new_page()
                errors = []
                pg.on('pageerror', lambda e: errors.append(str(e)))
                pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'fonts.g' not in m.text else None)
                pg.goto(url, wait_until='load')
                pg.wait_for_timeout(300)
                over = pg.evaluate('document.scrollingElement.scrollWidth - innerWidth')
                # sommaire: wide screens use the left column, others the header list
                sel = '.toc a[href="#restos"], .toc a[href="#carte"]' if w >= 1240 else '.toc-sum a[href="#restos"], .toc-sum a[href="#carte"]'
                land = None
                if pg.locator(sel).count():
                    a = pg.locator(sel).first
                    target = a.get_attribute('href')
                    a.click()
                    # smooth scrolling: wait until the page stops moving
                    last, still = None, 0
                    for _ in range(60):
                        pg.wait_for_timeout(120)
                        y = pg.evaluate('scrollY')
                        still = still + 1 if y == last else 0
                        last = y
                        if still >= 3:
                            break
                    land = pg.evaluate(f'Math.round(document.querySelector("{target}").getBoundingClientRect().top)')
                # a pin from a list opens the sheet
                sheet = None
                btn = pg.locator('table.list button.bul[data-pin]').first
                if btn.count():
                    btn.click()
                    pg.wait_for_timeout(500)
                    sheet = pg.evaluate('document.querySelector("#detail h3") ? document.querySelector("#detail h3").textContent : null')
                pg.evaluate('scrollTo(0,0)')
                pg.wait_for_timeout(200)
                shot = os.path.join(out_dir, f'{w}_{scheme}.png')
                pg.screenshot(path=shot)
                bad_land = land is not None and not (-2 <= land <= (130 if w < 1240 else 60))
                row = dict(size=w, scheme=scheme, errors=errors[:5], overflow_px=over, sommaire_top=land, sheet=sheet, shot=shot)
                fail = bool(errors) or over > 1 or bad_land or (btn.count() and not sheet)
                ok &= not fail
                report.append(row)
                print(f"{'OK ' if not fail else 'KO '} {w:>4} {scheme:5} débordement {over:>3} px · sommaire → {land} px · fiche « {sheet} »"
                      + (f' · erreurs {errors[:2]}' if errors else ''))
                ctx.close()
        b.close()
    with open(os.path.join(out_dir, 'report.json'), 'w') as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    return ok


if __name__ == '__main__':
    sys.exit(0 if main(sys.argv[1], sys.argv[2]) else 1)
