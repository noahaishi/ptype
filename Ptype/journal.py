import json
from datetime import datetime
from typing import Dict, List, Optional
import os

JOURNAL_FILE = 'journal.jsonl'

def append_entry(entry: Dict) -> None:
	entry = dict(entry)
	entry['timestamp'] = entry.get('timestamp') or datetime.utcnow().isoformat()
	with open(JOURNAL_FILE, 'a', encoding='utf-8') as f:
		f.write(json.dumps(entry, ensure_ascii=False) + '\n')

def read_entries(limit: Optional[int] = None) -> List[Dict]:
	if not os.path.exists(JOURNAL_FILE):
		return []
	rows: List[Dict] = []
	with open(JOURNAL_FILE, 'r', encoding='utf-8') as f:
		for line in f:
			line = line.strip()
			if not line:
				continue
			try:
				rows.append(json.loads(line))
			except Exception:
				continue
	return rows[-limit:] if limit else rows


