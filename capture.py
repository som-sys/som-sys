from pathlib import Path
import subprocess
import time
from urllib.request import urlopen
from playwright.sync_api import sync_playwright


def capture(browser, folder, port):
    script = 'app/streamlit_app.py' if folder == 'retail' else 'app.py'
    server = subprocess.Popen(['python','-m','streamlit','run',script,'--server.headless=true',
                               '--server.port',str(port)],cwd=folder)
    url = f'http://localhost:{port}'
    try:
        for _ in range(60):
            try:
                urlopen(url+'/_stcore/health',timeout=1).close()
                break
            except OSError:
                time.sleep(.5)
        page = browser.new_page(viewport={'width':1380,'height':1100})
        page.set_default_timeout(60000)
        page.goto(url)
        upload = page.locator('input[type=file]').first
        upload.wait_for(state='attached')
        if folder == 'app':
            page.get_by_text('Download report',exact=True).wait_for()
        elif folder == 'ml':
            upload.set_input_files('ml/sample_data/customers.csv')
            page.get_by_text('Fill in the details',exact=True).first.wait_for()
        elif folder == 'retail':
            upload.set_input_files([str(f) for f in Path('retail/example').glob('*.csv')])
            page.get_by_text('Prepare Power BI files',exact=True).click()
            page.get_by_text('Download Power BI data',exact=True).wait_for()
        else:
            upload.set_input_files('cluster/customers.csv')
            page.get_by_text('Run segmentation',exact=True).click()
            page.get_by_text('Your customer groups',exact=True).first.wait_for()
        page.evaluate('document.fonts.ready')
        page.screenshot(path=f'previews/{folder}.png')
    finally:
        server.terminate()
        server.wait()


if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for n, folder in enumerate(['app','ml','retail','cluster']):
            try:
                capture(browser,folder,8501+n)
            except Exception as error:
                print(folder, error)
        browser.close()
    assert len(list(Path('previews').glob('*.png'))) == 4
