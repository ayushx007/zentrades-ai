"""
Clara AI Pipeline Orchestrator.
Runs Pipeline A (demo → v1) and Pipeline B (onboarding → v2) end-to-end.
Designed to be idempotent, batch-capable, and fully logged.
"""

import os
import sys
import json
import time
import logging
import argparse
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

# Add scripts directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from extractor import TranscriptExtractor, AccountMemo
from agent_spec_generator import AgentSpecGenerator
from version_manager import VersionManager


# --- Logging Setup ---
def setup_logging(log_dir: str = "logs") -> logging.Logger:
    """Set up logging with file and console handlers."""
    os.makedirs(log_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = os.path.join(log_dir, f"pipeline_{timestamp}.log")

    logger = logging.getLogger("clara_pipeline")
    logger.setLevel(logging.DEBUG)

    # File handler
    fh = logging.FileHandler(log_file, encoding='utf-8')
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    ))
    logger.addHandler(fh)

    # Console handler - use stdout instead of stderr to avoid
    # PowerShell treating log output as error (exit code 1)
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%H:%M:%S'
    ))
    logger.addHandler(ch)

    return logger


class ClaraPipeline:
    """
    Main pipeline orchestrator.
    
    Pipeline A: Demo transcript → Account Memo (v1) + Agent Spec (v1)
    Pipeline B: Onboarding transcript → Account Memo (v2) + Agent Spec (v2) + Changelog
    """

    def __init__(self, base_dir: str = None):
        if base_dir is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.base_dir = base_dir
        self.data_dir = os.path.join(base_dir, "data", "transcripts")
        self.outputs_dir = os.path.join(base_dir, "outputs", "accounts")

        self.extractor = TranscriptExtractor()
        self.spec_generator = AgentSpecGenerator()
        self.version_manager = VersionManager(self.outputs_dir)

        self.logger = setup_logging(os.path.join(base_dir, "logs"))

    def run_pipeline_a(self, transcript_path: str,
                       account_id: str = None) -> Dict[str, Any]:
        """
        Pipeline A: Demo Call → Preliminary Agent (v1)
        
        Steps:
        1. Ingest transcript
        2. Extract structured data (rule-based)
        3. Generate Account Memo JSON
        4. Generate Retell Agent Draft Spec
        5. Store outputs (v1)
        6. Create task tracker item (JSON file)
        
        Args:
            transcript_path: Path to demo call transcript file
            account_id: Optional account ID override
        
        Returns:
            Result summary dict
        """
        self.logger.info("=" * 60)
        self.logger.info("PIPELINE A: Demo Call → Preliminary Agent (v1)")
        self.logger.info(f"Input: {transcript_path}")
        self.logger.info("=" * 60)

        result = {
            "pipeline": "A",
            "status": "started",
            "input_file": transcript_path,
            "account_id": None,
            "outputs": {},
            "errors": [],
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        try:
            # Step 1: Ingest transcript
            self.logger.info("Step 1: Ingesting transcript...")
            if not os.path.exists(transcript_path):
                raise FileNotFoundError(f"Transcript not found: {transcript_path}")

            with open(transcript_path, 'r', encoding='utf-8') as f:
                transcript = f.read()

            if not transcript.strip():
                raise ValueError("Transcript file is empty")

            self.logger.info(f"  Transcript loaded: {len(transcript)} characters")

            # Step 2: Extract structured data
            self.logger.info("Step 2: Extracting structured data...")
            memo = self.extractor.extract_from_transcript(
                transcript, call_type="demo", account_id=account_id
            )
            memo_dict = memo.to_dict()

            if not memo.company_name:
                self.logger.warning("  WARNING: Could not extract company name")
            else:
                self.logger.info(f"  Company: {memo.company_name}")

            self.logger.info(f"  Account ID: {memo.account_id}")
            self.logger.info(f"  Services found: {len(memo.services_supported)}")
            self.logger.info(f"  Unknowns flagged: {len(memo.questions_or_unknowns)}")

            result["account_id"] = memo.account_id

            # Step 3: Generate Agent Spec
            self.logger.info("Step 3: Generating Retell Agent Draft Spec (v1)...")
            agent_spec = self.spec_generator.generate_spec(memo_dict, version="v1")
            self.logger.info(f"  Agent: {agent_spec['agent_name']}")

            # Step 4: Store outputs
            self.logger.info("Step 4: Storing v1 outputs...")
            version_dir = self.version_manager.save_version(
                memo.account_id, "v1", memo_dict, agent_spec
            )
            self.logger.info(f"  Saved to: {version_dir}")

            # Step 5: Save transcript copy
            transcript_copy = os.path.join(version_dir, "source_transcript.txt")
            with open(transcript_copy, 'w', encoding='utf-8') as f:
                f.write(transcript)

            # Step 6: Create task tracker item
            self.logger.info("Step 5: Creating task tracker item...")
            task = self._create_task_item(memo_dict, "v1", transcript_path)
            task_path = os.path.join(version_dir, "task.json")
            with open(task_path, 'w', encoding='utf-8') as f:
                json.dump(task, f, indent=2)
            self.logger.info(f"  Task created: {task['task_id']}")

            result["status"] = "success"
            result["outputs"] = {
                "version_dir": version_dir,
                "account_memo": os.path.join(version_dir, "account_memo.json"),
                "agent_spec": os.path.join(version_dir, "agent_spec.json"),
                "task": task_path
            }

            self.logger.info("Pipeline A completed successfully!")
            self.logger.info(f"  Output directory: {version_dir}")

        except Exception as e:
            self.logger.error(f"Pipeline A failed: {str(e)}", exc_info=True)
            result["status"] = "failed"
            result["errors"].append(str(e))

        return result

    def run_pipeline_b(self, transcript_path: str,
                       account_id: str) -> Dict[str, Any]:
        """
        Pipeline B: Onboarding Call → Agent Modification (v1 → v2)
        
        Steps:
        1. Load v1 data
        2. Ingest onboarding transcript
        3. Extract updates
        4. Apply patch (merge v1 + updates)
        5. Generate updated Agent Spec (v2)
        6. Compute diff and changelog
        7. Store v2 outputs
        
        Args:
            transcript_path: Path to onboarding call transcript
            account_id: Account ID to update
        
        Returns:
            Result summary dict
        """
        self.logger.info("=" * 60)
        self.logger.info("PIPELINE B: Onboarding → Agent Modification (v1 → v2)")
        self.logger.info(f"Input: {transcript_path}")
        self.logger.info(f"Account: {account_id}")
        self.logger.info("=" * 60)

        result = {
            "pipeline": "B",
            "status": "started",
            "input_file": transcript_path,
            "account_id": account_id,
            "outputs": {},
            "changes_count": 0,
            "errors": [],
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        try:
            # Step 1: Load v1 data
            self.logger.info("Step 1: Loading v1 account data...")
            try:
                v1_memo, v1_spec = self.version_manager.load_version(account_id, "v1")
                self.logger.info(f"  Loaded v1 for: {v1_memo.get('company_name', account_id)}")
            except FileNotFoundError:
                raise FileNotFoundError(
                    f"No v1 data found for account {account_id}. "
                    "Run Pipeline A first."
                )

            # Step 2: Ingest onboarding transcript
            self.logger.info("Step 2: Ingesting onboarding transcript...")
            if not os.path.exists(transcript_path):
                raise FileNotFoundError(f"Transcript not found: {transcript_path}")

            with open(transcript_path, 'r', encoding='utf-8') as f:
                transcript = f.read()

            self.logger.info(f"  Transcript loaded: {len(transcript)} characters")

            # Step 3: Extract onboarding updates
            self.logger.info("Step 3: Extracting onboarding updates...")
            onboarding_memo = self.extractor.extract_from_transcript(
                transcript, call_type="onboarding", account_id=account_id
            )
            onboarding_dict = onboarding_memo.to_dict()
            self.logger.info(f"  Extracted {sum(1 for v in onboarding_dict.values() if not self._is_empty_val(v))} non-empty fields")

            # Step 4: Apply patch
            self.logger.info("Step 4: Applying patch (v1 + onboarding updates)...")
            v2_memo, patch_changes = self.version_manager.apply_patch(
                v1_memo, onboarding_dict
            )
            self.logger.info(f"  Applied {len(patch_changes)} changes")

            # Update version markers
            v2_memo["notes"] = v2_memo.get("notes", "") + " | Onboarding data applied."

            # Clean up questions_or_unknowns based on what is now known
            v2_memo["questions_or_unknowns"] = self._clean_unknowns(v2_memo)

            # Step 5: Generate v2 Agent Spec
            self.logger.info("Step 5: Generating Retell Agent Spec (v2)...")
            v2_spec = self.spec_generator.generate_spec(v2_memo, version="v2")
            self.logger.info(f"  Agent: {v2_spec['agent_name']} (v2)")

            # Step 6: Compute diff and changelog
            self.logger.info("Step 6: Computing diff and changelog...")
            diff_changes = self.version_manager.compute_diff(v1_memo, v2_memo)
            result["changes_count"] = len(diff_changes)
            self.logger.info(f"  Total diff entries: {len(diff_changes)}")

            changelog_content = self.version_manager.generate_changelog(
                account_id, diff_changes, "v1", "v2"
            )
            changelog_path = self.version_manager.save_changelog(account_id, changelog_content)
            self.logger.info(f"  Changelog saved: {changelog_path}")

            diff_path = self.version_manager.save_diff_json(account_id, diff_changes)
            self.logger.info(f"  Diff JSON saved: {diff_path}")

            # Also copy changelog to /changelog directory for easy access
            changelog_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "changelog")
            os.makedirs(changelog_dir, exist_ok=True)
            changelog_copy_path = os.path.join(changelog_dir, f"{account_id}_changelog.md")
            with open(changelog_copy_path, 'w', encoding='utf-8') as f:
                f.write(changelog_content)

            # Step 7: Store v2 outputs
            self.logger.info("Step 7: Storing v2 outputs...")
            version_dir = self.version_manager.save_version(
                account_id, "v2", v2_memo, v2_spec
            )
            self.logger.info(f"  Saved to: {version_dir}")

            # Save onboarding transcript copy
            transcript_copy = os.path.join(version_dir, "source_transcript.txt")
            with open(transcript_copy, 'w', encoding='utf-8') as f:
                f.write(transcript)

            # Update task
            task = self._create_task_item(v2_memo, "v2", transcript_path)
            task["changes_from_v1"] = len(diff_changes)
            task_path = os.path.join(version_dir, "task.json")
            with open(task_path, 'w', encoding='utf-8') as f:
                json.dump(task, f, indent=2)

            result["status"] = "success"
            result["outputs"] = {
                "version_dir": version_dir,
                "account_memo": os.path.join(version_dir, "account_memo.json"),
                "agent_spec": os.path.join(version_dir, "agent_spec.json"),
                "changelog": changelog_path,
                "diff_json": diff_path,
                "task": task_path
            }

            self.logger.info("Pipeline B completed successfully!")
            self.logger.info(f"  Output directory: {version_dir}")
            self.logger.info(f"  Changes applied: {len(diff_changes)}")

        except Exception as e:
            self.logger.error(f"Pipeline B failed: {str(e)}", exc_info=True)
            result["status"] = "failed"
            result["errors"].append(str(e))

        return result

    def run_batch(self, manifest_path: str = None) -> Dict[str, Any]:
        """
        Run the pipeline on all files in the data directory (batch mode).
        
        Looks for a manifest file or auto-discovers transcripts.
        
        Args:
            manifest_path: Optional path to a JSON manifest listing files
        
        Returns:
            Batch result summary
        """
        self.logger.info("=" * 60)
        self.logger.info("BATCH MODE: Processing all transcripts")
        self.logger.info("=" * 60)

        batch_result = {
            "mode": "batch",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "results": [],
            "summary": {"total": 0, "success": 0, "failed": 0}
        }

        if manifest_path and os.path.exists(manifest_path):
            with open(manifest_path, 'r', encoding='utf-8') as f:
                manifest = json.load(f)
            entries = manifest.get("files", [])
        else:
            entries = self._auto_discover_transcripts()

        batch_result["summary"]["total"] = len(entries)

        for entry in entries:
            self.logger.info(f"\nProcessing: {entry.get('file', 'unknown')}")

            try:
                if entry["type"] == "demo":
                    result = self._run_with_retry(
                        self.run_pipeline_a,
                        entry["file"],
                        account_id=entry.get("account_id")
                    )
                elif entry["type"] == "onboarding":
                    if not entry.get("account_id"):
                        self.logger.warning("  Skipping: no account_id for onboarding file")
                        continue
                    result = self._run_with_retry(
                        self.run_pipeline_b,
                        entry["file"],
                        account_id=entry["account_id"]
                    )
                else:
                    self.logger.warning(f"  Unknown type: {entry.get('type')}")
                    continue

                batch_result["results"].append(result)
                if result["status"] == "success":
                    batch_result["summary"]["success"] += 1
                else:
                    batch_result["summary"]["failed"] += 1

            except Exception as e:
                self.logger.error(f"  Error: {str(e)}")
                batch_result["summary"]["failed"] += 1
                batch_result["results"].append({
                    "file": entry.get("file"),
                    "status": "failed",
                    "error": str(e)
                })

        # Save batch summary
        summary_path = os.path.join(self.outputs_dir, "batch_summary.json")
        os.makedirs(os.path.dirname(summary_path), exist_ok=True)
        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump(batch_result, f, indent=2)

        self.logger.info("\n" + "=" * 60)
        self.logger.info("BATCH COMPLETE")
        self.logger.info(f"  Total: {batch_result['summary']['total']}")
        self.logger.info(f"  Success: {batch_result['summary']['success']}")
        self.logger.info(f"  Failed: {batch_result['summary']['failed']}")
        self.logger.info("=" * 60)

        return batch_result

    def _auto_discover_transcripts(self) -> List[Dict]:
        """Auto-discover transcript files in the data directory."""
        entries = []

        # Demo transcripts
        demo_dir = os.path.join(self.data_dir, "demo")
        if os.path.exists(demo_dir):
            for fname in sorted(os.listdir(demo_dir)):
                if fname.endswith('.txt'):
                    entries.append({
                        "file": os.path.join(demo_dir, fname),
                        "type": "demo",
                        "account_id": None  # Will be auto-generated
                    })

        # Onboarding transcripts
        onboarding_dir = os.path.join(self.data_dir, "onboarding")
        if os.path.exists(onboarding_dir):
            for fname in sorted(os.listdir(onboarding_dir)):
                if fname.endswith('.txt'):
                    # Try to match account_id from filename
                    base = fname.replace('.txt', '').replace('_onboarding', '')
                    # Look for matching demo output
                    account_id = self._find_account_id_for_file(base)
                    if account_id:
                        entries.append({
                            "file": os.path.join(onboarding_dir, fname),
                            "type": "onboarding",
                            "account_id": account_id
                        })
                    else:
                        self.logger.warning(
                            f"  Could not find matching account for onboarding file: {fname}"
                        )

        return entries

    def _find_account_id_for_file(self, base_name: str) -> Optional[str]:
        """Try to find an existing account ID matching a filename."""
        if os.path.exists(self.outputs_dir):
            for account_dir in os.listdir(self.outputs_dir):
                account_path = os.path.join(self.outputs_dir, account_dir)
                if os.path.isdir(account_path):
                    # Check if name matches
                    slug = base_name.upper().replace(' ', '_').replace('-', '_')
                    if slug in account_dir or account_dir in f"ACC_{slug}":
                        return account_dir
        return None

    def _create_task_item(self, memo: Dict, version: str,
                          source_file: str) -> Dict:
        """Create a task tracker item (JSON substitute for Asana)."""
        return {
            "task_id": f"TASK-{memo.get('account_id', 'UNKNOWN')}-{version.upper()}",
            "title": f"Configure Clara Agent for {memo.get('company_name', 'Unknown')} ({version})",
            "status": "pending_review",
            "priority": "medium",
            "assignee": "onboarding_team",
            "account_id": memo.get("account_id", ""),
            "company_name": memo.get("company_name", ""),
            "version": version,
            "source_file": source_file,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "checklist": [
                {"item": "Review extracted account memo", "done": False},
                {"item": "Verify services and routing rules", "done": False},
                {"item": "Review generated agent prompt", "done": False},
                {"item": "Test agent configuration in Retell", "done": False},
                {"item": "Send for client approval", "done": False}
            ],
            "unknowns": memo.get("questions_or_unknowns", [])
        }

    def _run_with_retry(self, func, *args, max_retries: int = 2,
                         delay: float = 1.0, **kwargs) -> Dict[str, Any]:
        """
        Run a pipeline function with automatic retry on failure.
        
        Args:
            func: Pipeline method to call (run_pipeline_a or run_pipeline_b)
            max_retries: Maximum retry attempts (default: 2)
            delay: Seconds to wait between retries
        
        Returns:
            Pipeline result dict
        """
        last_result = None
        for attempt in range(1, max_retries + 1):
            result = func(*args, **kwargs)
            if result["status"] == "success":
                return result
            last_result = result
            if attempt < max_retries:
                self.logger.warning(
                    f"  Attempt {attempt} failed, retrying in {delay}s..."
                )
                time.sleep(delay)
        self.logger.error(f"  All {max_retries} attempts failed.")
        return last_result

    def _is_empty_val(self, val) -> bool:
        """Check if a value is empty."""
        if val is None:
            return True
        if isinstance(val, str) and val.strip() == "":
            return True
        if isinstance(val, (list, dict)) and len(val) == 0:
            return True
        return False

    def _clean_unknowns(self, memo: Dict) -> List[str]:
        """Remove questions_or_unknowns that have been answered in v2 data."""
        unknowns = memo.get("questions_or_unknowns", [])
        if not unknowns:
            return unknowns

        resolved = []
        bh = memo.get("business_hours", {})

        for q in unknowns:
            q_lower = q.lower()
            # Check if the question has been answered
            if "business days" in q_lower and bh.get("days"):
                resolved.append(q)
            elif "end time" in q_lower and bh.get("end"):
                resolved.append(q)
            elif "start time" in q_lower and bh.get("start"):
                resolved.append(q)
            elif "timezone" in q_lower and bh.get("timezone"):
                resolved.append(q)
            elif "call transfer timeout" in q_lower and memo.get("call_transfer_rules", {}).get("timeout_seconds") is not None:
                resolved.append(q)
            elif "failure message" in q_lower and memo.get("call_transfer_rules", {}).get("failure_message"):
                resolved.append(q)

        remaining = [q for q in unknowns if q not in resolved]

        # Add new unknowns for things still not confirmed
        if not bh.get("end"):
            if not any("end time" in q.lower() for q in remaining):
                remaining.append("Business hours end time not confirmed during onboarding")

        return remaining


# --- CLI Interface ---
def main():
    parser = argparse.ArgumentParser(
        description="Clara AI Pipeline - Demo/Onboarding → Agent Configuration"
    )
    subparsers = parser.add_subparsers(dest="command", help="Pipeline command")

    # Pipeline A
    p_a = subparsers.add_parser("demo", help="Run Pipeline A (demo → v1)")
    p_a.add_argument("transcript", help="Path to demo call transcript")
    p_a.add_argument("--account-id", help="Override account ID")

    # Pipeline B
    p_b = subparsers.add_parser("onboarding", help="Run Pipeline B (onboarding → v2)")
    p_b.add_argument("transcript", help="Path to onboarding call transcript")
    p_b.add_argument("account_id", help="Account ID to update")

    # Batch mode
    p_batch = subparsers.add_parser("batch", help="Run batch processing")
    p_batch.add_argument("--manifest", help="Path to manifest JSON file")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    pipeline = ClaraPipeline()

    if args.command == "demo":
        result = pipeline.run_pipeline_a(args.transcript, args.account_id)
    elif args.command == "onboarding":
        result = pipeline.run_pipeline_b(args.transcript, args.account_id)
    elif args.command == "batch":
        result = pipeline.run_batch(args.manifest)

    # Print summary
    print("\n" + json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
