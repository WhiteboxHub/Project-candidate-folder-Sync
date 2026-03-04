import logging
import os
from datetime import datetime
import uuid

def setup_logger():
    if not os.path.exists('logs'):
        os.makedirs('logs')
    
    run_id = str(uuid.uuid4())[:8]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_filename = f"logs/run_{timestamp}_{run_id}.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_filename),
            logging.StreamHandler()
        ]
    )
    
    logger = logging.getLogger('EmailToDrive')
    return logger, run_id

class RunSummary:
    def __init__(self, run_id):
        self.run_id = run_id
        self.timestamp = datetime.now()
        self.total_emails_scanned = 0
        self.emails_processed = 0
        self.emails_skipped_no_match = []
        self.folders_created = 0
        self.folders_reused = 0
        self.db_rows_updated = 0

    def log_summary(self, logger):
        logger.info("=" * 50)
        logger.info(f"RUN SUMMARY - ID: {self.run_id}")
        logger.info(f"Timestamp: {self.timestamp}")
        logger.info(f"Total emails scanned: {self.total_emails_scanned}")
        logger.info(f"Emails processed (matched): {self.emails_processed}")
        logger.info(f"Emails skipped (no match): {len(self.emails_skipped_no_match)}")
        for skip in self.emails_skipped_no_match:
            logger.info(f"  - Skipped: {skip}")
        logger.info(f"Folders created: {self.folders_created}")
        logger.info(f"Folders reused: {self.folders_reused}")
        logger.info(f"DB rows updated: {self.db_rows_updated}")
        logger.info("=" * 50)
