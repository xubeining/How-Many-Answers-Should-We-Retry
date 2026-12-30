"""Offline parsing and screening. Evaluation labels never enter the screen."""
import re
import tokenize
if __package__:
    from .literal import parse_literal, score, CALL_MARK
else:
    from literal import parse_literal, score, CALL_MARK


def parse(text,choices,extended=False):
    text=text.replace('*','').strip()
    rx=r'(?im)^\s*(?:(?:the )?(?:correct )?(?:answer|option)(?: is)?[ :]*|option label[: ]*)?[\[(]?([A-E1-5])(?=$|[).:\],\s])'
    if extended:rx=rx.replace('A-E1-5','A-J')
    matches=set(m.upper() for m in re.findall(rx,text) if m.upper() in choices)
    if len(matches)==1:return next(iter(matches))
    return ''


def decode(text):
    # First fenced candidate, otherwise raw response. No repair or test-driven re-selection.
    m=re.search(r'(?im)^[ \t]*\x60{3}(?:python3?|py)?[ \t]*\r?\n',text)
    if m:
        text=text[m.end():]
        end=re.search(r'(?m)^[ \t]*\x60{3}[ \t]*\r?$',text)
        if end:text=text[:end.start()]
    return text.strip()


def choice_grade(response, labels, gold, *, extended=False):
    if gold not in labels:
        raise ValueError("Expected an answer key from the available labels")
    return int(parse(response, labels, extended) == gold)


def output_status(prompt, response):
    """Return (invalid, parsed value) before seeing the reference answer."""
    _, marker, call = prompt.rpartition(CALL_MARK)
    if not marker or not call:
        raise ValueError("Unexpected prompt format")
    try:
        value = parse_literal(response)
    except (ValueError, SyntaxError, TypeError, tokenize.TokenError, OverflowError, RecursionError):
        return True, None
    return call in response, value


def accept(original_bad, retry_bad, repair_probability, harm_probability, *, equal_values=False):
    """Use equal_values only for parsed QA labels and parsed output predictions."""
    same = ((original_bad and retry_bad) or
            (not original_bad and not retry_bad and equal_values))
    return not (retry_bad or same) and (original_bad or repair_probability > harm_probability)


def paired_gains(original, retry, keep, flagged):
    """Return screened gain and gain from accepting only known errors."""
    if flagged and original:
        raise ValueError("A known-error flag on a correct original invalidates the fallback")
    gain = int(keep) * (int(retry) - int(original))
    return gain, int(flagged) * gain
