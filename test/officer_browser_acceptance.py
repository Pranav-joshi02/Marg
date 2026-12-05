"""Exercise the officer UI on an explicitly selected synthetic staging deployment.

Run with Python Playwright and Chromium installed. Set MARG_ACCEPTANCE_URL,
MARG_ACCEPTANCE_EMAIL and MARG_ACCEPTANCE_PASSWORD for a staging officer.
Each run retains a new synthetic project and its review history.
"""
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from uuid import uuid4


def main():
    from playwright.sync_api import expect, sync_playwright
    base = os.environ['MARG_ACCEPTANCE_URL'].rstrip('/')
    if urlsplit(base).scheme != 'https':
        raise ValueError('Choose an HTTPS staging deployment.')
    email = os.environ['MARG_ACCEPTANCE_EMAIL']
    password = os.environ['MARG_ACCEPTANCE_PASSWORD']
    fixtures = Path(__file__).resolve().parents[1] / 'fixtures/officer-review'
    with sync_playwright() as playwright, TemporaryDirectory() as recordings:
        browser = playwright.chromium.launch()
        context = browser.new_context()
        page = context.new_page()
        page.goto(base + '/projects')
        page.get_by_label('Email').fill(email)
        page.get_by_label('Password').fill(password)
        page.get_by_role('button', name='Sign in', exact=True).click()
        expect(page.get_by_role('button', name='New project')).to_be_visible()
        # Record the synthetic workspace only, after sign-in.
        review = browser.new_context(storage_state=context.storage_state(), record_video_dir=recordings)
        context.close()
        page = review.new_page()
        page.goto(base + '/projects')
        page.get_by_role('button', name='New project').click()
        page.get_by_label('Project name').fill('Synthetic officer acceptance ' + uuid4().hex[:8])
        page.get_by_role('button', name='Create project').click()
        page.wait_for_url('**/overview')
        project = page.url.rsplit('/', 1)[0]
        page.goto(project + '/rules')
        title = 'Fixture span comparison'
        page.get_by_role('button', name='Draft rule').click()
        page.get_by_label('Rule title').fill(title)
        page.get_by_label('Tolerance').fill('0.1')
        page.get_by_label('Basis').fill('Synthetic span agreement test.')
        page.get_by_role('button', name='Save draft').click()
        row = page.get_by_role('row').filter(has_text=title)
        row.get_by_label('Approval reason').fill('Reviewed synthetic fixture.')
        row.get_by_role('button', name='Activate').click()
        expect(row).to_contain_text(re.compile('active', re.I))

        def upload(filename, role, previous=None):
            page.goto(project + '/documents')
            if previous:
                page.get_by_label('Replace active source').select_option(label=previous)
            page.get_by_label('Source role').select_option(role)
            page.locator('input[name=files]').set_input_files(fixtures / filename)
            page.get_by_role('button', name='Upload and validate').click()
            expect(page.get_by_role('link', name=filename, exact=True)).to_be_visible(timeout=120000)

        upload('schedule.pdf', 'schedule')
        upload('drawing.pdf', 'drawing')
        page.goto(project + '/observations')
        finding = page.get_by_role('row').filter(has_text='B-81').filter(has_text=title)
        finding.get_by_role('button').click()
        dialog = page.get_by_role('dialog')
        expect(dialog.locator('.trace')).to_contain_text('5 m')
        cards = dialog.locator('.proof-grid article')
        expect(cards).to_have_count(2)
        for card in cards.all():
            card.get_by_role('button', name='Show source page').click()
            expect(card.get_by_role('img')).to_be_visible()
        dialog.get_by_label('Action', exact=True).select_option('confirmed')
        dialog.get_by_label('Reason', exact=True).fill('Compared both synthetic PDF pages.')
        dialog.get_by_role('button', name='Save decision').click()
        expect(dialog.locator('.timeline')).to_contain_text('Compared both synthetic PDF pages.')
        upload('corrected-drawing.pdf', 'drawing', 'drawing.pdf')
        page.goto(project + '/observations')
        expect(finding).to_contain_text(re.compile('Historical.*Pass', re.I | re.S))
        video = page.video
        review.close()
        video.save_as('officer-acceptance-' + project.rsplit('/', 1)[1] + '.webm')
        browser.close()
        print('Passed officer browser acceptance for', project)


if __name__ == '__main__':
    main()
