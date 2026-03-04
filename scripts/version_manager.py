"""
Versioning and Diff System.
Manages v1 → v2 transitions, produces changelogs, and handles conflict resolution.
"""

import json
import os
from typing import Dict, Any, List, Tuple
from datetime import datetime, timezone
from copy import deepcopy


class VersionManager:
    """Manages versioned account memos and agent specs with diff tracking."""

    def __init__(self, outputs_dir: str = "outputs/accounts"):
        self.outputs_dir = outputs_dir

    def get_account_dir(self, account_id: str) -> str:
        """Get the base directory for an account."""
        return os.path.join(self.outputs_dir, account_id)

    def get_version_dir(self, account_id: str, version: str) -> str:
        """Get the version directory for an account."""
        return os.path.join(self.get_account_dir(account_id), version)

    def save_version(self, account_id: str, version: str,
                     memo: Dict, agent_spec: Dict) -> str:
        """
        Save a version of account memo and agent spec.
        
        Returns:
            Path to the version directory
        """
        version_dir = self.get_version_dir(account_id, version)
        os.makedirs(version_dir, exist_ok=True)

        # Save account memo
        memo_path = os.path.join(version_dir, "account_memo.json")
        with open(memo_path, 'w', encoding='utf-8') as f:
            json.dump(memo, f, indent=2)

        # Save agent spec
        spec_path = os.path.join(version_dir, "agent_spec.json")
        with open(spec_path, 'w', encoding='utf-8') as f:
            json.dump(agent_spec, f, indent=2)

        # Save metadata
        meta = {
            "account_id": account_id,
            "version": version,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "files": ["account_memo.json", "agent_spec.json"]
        }
        meta_path = os.path.join(version_dir, "metadata.json")
        with open(meta_path, 'w', encoding='utf-8') as f:
            json.dump(meta, f, indent=2)

        return version_dir

    def load_version(self, account_id: str, version: str) -> Tuple[Dict, Dict]:
        """Load account memo and agent spec for a given version."""
        version_dir = self.get_version_dir(account_id, version)

        memo_path = os.path.join(version_dir, "account_memo.json")
        spec_path = os.path.join(version_dir, "agent_spec.json")

        with open(memo_path, 'r', encoding='utf-8') as f:
            memo = json.load(f)

        with open(spec_path, 'r', encoding='utf-8') as f:
            spec = json.load(f)

        return memo, spec

    def compute_diff(self, old_data: Dict, new_data: Dict,
                     path: str = "") -> List[Dict[str, Any]]:
        """
        Compute the diff between two dictionaries.
        
        Returns:
            List of change records
        """
        changes = []

        all_keys = set(list(old_data.keys()) + list(new_data.keys()))

        for key in sorted(all_keys):
            current_path = f"{path}.{key}" if path else key
            old_val = old_data.get(key)
            new_val = new_data.get(key)

            if key not in old_data:
                changes.append({
                    "field": current_path,
                    "change_type": "added",
                    "old_value": None,
                    "new_value": new_val,
                    "reason": "New field from onboarding"
                })
            elif key not in new_data:
                changes.append({
                    "field": current_path,
                    "change_type": "removed",
                    "old_value": old_val,
                    "new_value": None,
                    "reason": "Field removed during update"
                })
            elif isinstance(old_val, dict) and isinstance(new_val, dict):
                # Recurse into nested dicts
                changes.extend(self.compute_diff(old_val, new_val, current_path))
            elif isinstance(old_val, list) and isinstance(new_val, list):
                if set(map(str, old_val)) != set(map(str, new_val)):
                    added = [x for x in new_val if x not in old_val]
                    removed = [x for x in old_val if x not in new_val]
                    change = {
                        "field": current_path,
                        "change_type": "modified",
                        "old_value": old_val,
                        "new_value": new_val,
                    }
                    if added:
                        change["items_added"] = added
                    if removed:
                        change["items_removed"] = removed
                    change["reason"] = "Updated from onboarding data"
                    changes.append(change)
            elif old_val != new_val:
                changes.append({
                    "field": current_path,
                    "change_type": "modified",
                    "old_value": old_val,
                    "new_value": new_val,
                    "reason": "Updated from onboarding data"
                })

        return changes

    def apply_patch(self, base_memo: Dict, updates: Dict,
                    overwrite_empty_only: bool = False) -> Tuple[Dict, List[Dict]]:
        """
        Apply updates from onboarding data to a base (v1) memo.
        Preserves v1 values when the update value is empty/null.
        Only overwrites v1 values when the update has genuinely new data.
        
        Args:
            base_memo: The v1 account memo
            updates: New data from onboarding
            overwrite_empty_only: If True, only fill in empty fields
        
        Returns:
            Tuple of (patched_memo, list_of_changes)
        """
        patched = deepcopy(base_memo)
        changes = []

        for key, new_val in updates.items():
            # Skip if update value is empty — never overwrite with nothing
            if self._is_empty(new_val):
                continue

            if key not in patched:
                patched[key] = new_val
                changes.append({
                    "field": key,
                    "action": "added",
                    "value": new_val
                })
                continue

            old_val = patched[key]

            # Handle empty/null base values — fill in with new data
            if self._is_empty(old_val):
                patched[key] = new_val
                changes.append({
                    "field": key,
                    "action": "filled",
                    "old_value": old_val,
                    "new_value": new_val
                })
                continue

            if overwrite_empty_only:
                continue

            # Handle dict merging (recursive, same rules apply)
            if isinstance(old_val, dict) and isinstance(new_val, dict):
                merged, sub_changes = self.apply_patch(old_val, new_val, overwrite_empty_only)
                patched[key] = merged
                for sc in sub_changes:
                    sc["field"] = f"{key}.{sc['field']}"
                    changes.append(sc)
                continue

            # Handle list merging (union — add new items, keep existing)
            if isinstance(old_val, list) and isinstance(new_val, list):
                combined = list(old_val)
                added = []
                for item in new_val:
                    if item not in combined:
                        combined.append(item)
                        added.append(item)
                if added:
                    patched[key] = combined
                    changes.append({
                        "field": key,
                        "action": "extended",
                        "items_added": added
                    })
                continue

            # Direct overwrite for scalars — only if values differ
            if old_val != new_val:
                patched[key] = new_val
                changes.append({
                    "field": key,
                    "action": "overwritten",
                    "old_value": old_val,
                    "new_value": new_val
                })

        return patched, changes

    def _is_empty(self, val) -> bool:
        """Check if a value is effectively empty."""
        if val is None:
            return True
        if isinstance(val, str) and val.strip() == "":
            return True
        if isinstance(val, list) and len(val) == 0:
            return True
        if isinstance(val, dict) and all(self._is_empty(v) for v in val.values()):
            return True
        return False

    def generate_changelog(self, account_id: str, changes: List[Dict],
                           old_version: str = "v1",
                           new_version: str = "v2") -> str:
        """
        Generate a human-readable changelog.
        
        Returns:
            Changelog content as markdown string
        """
        lines = [
            f"# Changelog: {account_id}",
            f"## {old_version} → {new_version}",
            f"**Generated:** {datetime.now(timezone.utc).isoformat()}",
            "",
            "### Changes",
            ""
        ]

        if not changes:
            lines.append("No changes detected.")
        else:
            for i, change in enumerate(changes, 1):
                field = change.get("field", "unknown")
                change_type = change.get("change_type", change.get("action", "modified"))
                old_val = change.get("old_value", "")
                new_val = change.get("new_value", "")
                reason = change.get("reason", "")

                lines.append(f"#### {i}. `{field}` — {change_type}")

                if old_val is not None and old_val != "":
                    old_display = json.dumps(old_val) if isinstance(old_val, (dict, list)) else str(old_val)
                    lines.append(f"- **Previous:** {old_display}")

                if new_val is not None:
                    new_display = json.dumps(new_val) if isinstance(new_val, (dict, list)) else str(new_val)
                    lines.append(f"- **Updated:** {new_display}")

                if change.get("items_added"):
                    lines.append(f"- **Items Added:** {json.dumps(change['items_added'])}")

                if change.get("items_removed"):
                    lines.append(f"- **Items Removed:** {json.dumps(change['items_removed'])}")

                if reason:
                    lines.append(f"- **Reason:** {reason}")

                lines.append("")

        return "\n".join(lines)

    def save_changelog(self, account_id: str, changelog_content: str) -> str:
        """Save changelog to the account directory."""
        account_dir = self.get_account_dir(account_id)
        os.makedirs(account_dir, exist_ok=True)
        changelog_path = os.path.join(account_dir, "changelog.md")
        with open(changelog_path, 'w', encoding='utf-8') as f:
            f.write(changelog_content)

        return changelog_path

    def save_diff_json(self, account_id: str, changes: List[Dict]) -> str:
        """Save structured diff as JSON."""
        account_dir = self.get_account_dir(account_id)
        os.makedirs(account_dir, exist_ok=True)
        diff_path = os.path.join(account_dir, "changes.json")
        with open(diff_path, 'w', encoding='utf-8') as f:
            json.dump({
                "account_id": account_id,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "changes": changes
            }, f, indent=2)
        return diff_path
