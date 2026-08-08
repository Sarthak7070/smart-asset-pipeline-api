# src/app/services/pipeline_worker.py
import csv
import io
import logging
from datetime import datetime, timezone
from typing import List

from sqlalchemy import select
from smart_data_pipeline.database import AsyncSessionLocal
from smart_data_pipeline.models.pipeline import ProcessingJobTable, ProcessedRecordTable, JobStatus

logger = logging.getLogger(__name__)


async def process_csv_pipeline_task(job_id: int, file_content: bytes):
    """Background task to parse CSV content, perform data transformations, and persist records."""
    async with AsyncSessionLocal() as db:
        # 1. Retrieve job record
        query = select(ProcessingJobTable).where(ProcessingJobTable.id == job_id)
        result = await db.execute(query)
        job = result.scalar_one_or_none()

        if not job:
            logger.error(f"Processing job ID {job_id} not found.")
            return

        # Update status to PROCESSING
        job.status = JobStatus.PROCESSING
        job.updated_at = datetime.now(timezone.utc)
        await db.commit()

        try:
            # 2. Decode file byte string to text stream
            text_stream = io.StringIO(file_content.decode("utf-8"))
            reader = csv.DictReader(text_stream)

            # Expected CSV headers: entity_name, metric_value, category
            records_to_insert: List[ProcessedRecordTable] = []
            processed_count = 0
            failed_count = 0
            error_details: List[str] = []

            for row_idx, row in enumerate(reader, start=1):
                try:
                    # Clean and validate row data
                    entity_name = row.get("entity_name", "").strip()
                    raw_metric = row.get("metric_value", "0").strip()
                    category = row.get("category", "General").strip()

                    if not entity_name:
                        failed_count += 1
                        error_details.append(f"Row {row_idx}: Missing entity_name.")
                        continue

                    # Transformation: Parse float metric
                    metric_value = float(raw_metric)

                    # Build output ORM object
                    record = ProcessedRecordTable(
                        job_id=job.id,
                        entity_name=entity_name,
                        metric_value=metric_value,
                        category=category
                    )
                    records_to_insert.append(record)
                    processed_count += 1

                except ValueError as ve:
                    failed_count += 1
                    error_details.append(f"Row {row_idx}: Invalid metric value '{raw_metric}'. Error: {str(ve)}")
                except Exception as e:
                    failed_count += 1
                    error_details.append(f"Row {row_idx}: Unexpected parsing error - {str(e)}")

            # 3. Batch Database Persistence
            if records_to_insert:
                db.add_all(records_to_insert)

            # 4. Update Job Final Audit Status
            job.total_records = processed_count + failed_count
            job.processed_records = processed_count
            job.failed_records = failed_count
            job.status = JobStatus.COMPLETED if processed_count > 0 or failed_count == 0 else JobStatus.FAILED

            if error_details:
                # Retain first 10 error entries in audit log to manage database text storage
                job.error_log = "\n".join(error_details[:10])

            job.updated_at = datetime.now(timezone.utc)
            await db.commit()
            logger.info(f"Successfully finished processing job ID {job_id}.")

        except Exception as fatal_err:
            await db.rollback()
            # Fetch job again to log fatal error
            res = await db.execute(select(ProcessingJobTable).where(ProcessingJobTable.id == job_id))
            job_fatal = res.scalar_one_or_none()
            if job_fatal:
                job_fatal.status = JobStatus.FAILED
                job_fatal.error_log = f"Fatal pipeline failure: {str(fatal_err)}"
                job_fatal.updated_at = datetime.now(timezone.utc)
                await db.commit()
            logger.error(f"Fatal error processing job ID {job_id}: {fatal_err}")