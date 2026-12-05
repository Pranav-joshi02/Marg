import logging
import time
from threading import Event, Thread

from fastapi import HTTPException

from .api import EDITOR, authorize, commit_upload, repo
from .extraction import extract
from .repository import get_blob

log = logging.getLogger(__name__)


def process(job):
    project_id, user = job['project'], job['actor']
    authorize(repo.read(project_id), user, EDITOR | {'uploader'})
    payload = job['payload']
    incoming = []
    stop = Event()
    def heartbeat():
        while not stop.wait(60):
            try:
                if not repo.renew_ingestion(job):
                    stop.set()
            except Exception as error:
                log.warning('Lease renewal failed for %s (%s)', job['id'], type(error).__name__)
    thread = Thread(target=heartbeat, daemon=True)
    thread.start()
    try:
        for source in payload['sources']:
            if stop.is_set():
                raise RuntimeError('Ingestion lease expired')
            incoming.extend(extract(source['name'], get_blob(source['key']), source['role'], project_id))
        commit_upload(project_id, user, payload['supersedes'], incoming, job)
    finally:
        stop.set()
        thread.join()


def main():
    if not repo.pg:
        raise SystemExit('The ingestion worker requires shared mode.')
    logging.basicConfig(level=logging.INFO)
    while True:
        try:
            job = repo.claim_ingestion()
            if not job:
                time.sleep(2)
                continue
            try:
                process(job)
            except HTTPException as error:
                repo.fail_ingestion(job, str(error.detail), False)
            except Exception as error:
                log.error('Ingestion job %s failed with %s', job['id'], type(error).__name__)
                repo.fail_ingestion(job, 'The worker could not process the source.', True)
        except Exception as error:
            log.error('Queue unavailable (%s)', type(error).__name__)
            time.sleep(5)


if __name__ == '__main__':
    main()
