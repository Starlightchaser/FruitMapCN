import re
import unicodedata


def _month_text(label: str) -> str:
    text = unicodedata.normalize('NFKC', str(label or '')).strip()
    text = re.sub(r'\([^)]*\)', '', text)
    text = re.sub(r'次年|翌年|下年|来年', '', text)
    text = re.sub(r'含冷藏|含储藏|冷藏供应|储藏供应', '', text)
    text = text.replace('月份', '').replace('月', '')
    return re.sub(r'[–—~～至到]', '-', text).strip()


def parse_months(label: str) -> list[int]:
    text = unicodedata.normalize('NFKC', str(label or '')).strip()
    if not text or any(word in text for word in ('待补', '未知', '不详')):
        return []
    if '全年' in text:
        return list(range(1, 13))
    text = _month_text(text)
    months = set()
    for part in re.split(r'[,，、;；/\s]+', text):
        if not part:
            continue
        m = re.fullmatch(r'(\d{1,2})(?:-(\d{1,2}))?', part)
        if not m:
            raise ValueError(f'无法解析月份：{label}')
        start, end = int(m[1]), int(m[2] or m[1])
        if not (1 <= start <= 12 and 1 <= end <= 12):
            raise ValueError(f'月份超出 1–12：{label}')
        months.update(range(start, end + 1) if start <= end else [*range(start, 13), *range(1, end + 1)])
    return sorted(months)


def normalize_month_label(label: str) -> str:
    """Keep separate and wrapping windows; month numbers are always derived."""
    months = parse_months(label)
    if not months:
        return '月份待补'
    if '全年' in str(label):
        return '1-12月'
    parts = re.split(r'[,，、;；/\s]+', _month_text(label))
    return '、'.join(part + '月' for part in parts if part)


def month_status(basis: str, months: list[int]) -> str:
    if not months:
        return 'pending'
    if '估' in basis or '冷藏' in basis or '储藏' in basis:
        return 'estimated'
    if '已核验' in basis and not any(x in basis for x in ('未核验', '待核验', '尚未核验', '未经核验')):
        return 'verified'
    return 'sourced'
