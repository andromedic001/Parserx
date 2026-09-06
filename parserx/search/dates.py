"""Inclusive calendar-date filtering in the computer's local timezone."""
import re
from datetime import date, datetime, time, timedelta
from email.utils import parsedate_to_datetime


def parse_date_range(start_text='', end_text=''):
    dates = []
    for label, text in [('From', start_text.strip()), ('To', end_text.strip())]:
        if not text:
            dates.append(None)
            continue
        try:
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', text):
                raise ValueError
            value = date.fromisoformat(text)
            if value.year < 1970 or value.year > 9998:
                raise ValueError
            dates.append(value)
        except ValueError:
            raise ValueError(f'{label}: enter a valid date as YYYY-MM-DD (1970–9998).') from None
    start, end = dates
    if start and end and start > end:
        raise ValueError('From must be on or before To.')
    return start, end


def gmail_date_query(start, end):
    terms = []
    if start:
        terms.append(f'after:{int(datetime.combine(start, time.min).timestamp())}')
    if end:
        next_day = end + timedelta(days=1)
        terms.append(f'before:{int(datetime.combine(next_day, time.min).timestamp())}')
    return ' '.join(terms)


def filter_mbox_dates(messages, start, end):
    if not start and not end:
        return messages, 0
    filtered, invalid = [], 0
    for message in messages:
        try:
            value = parsedate_to_datetime(message.get('date', '')).astimezone().date()
        except (TypeError, ValueError, OverflowError, OSError, AttributeError):
            invalid += 1
            continue
        if (not start or value >= start) and (not end or value <= end):
            filtered.append(message)
    return filtered, invalid
