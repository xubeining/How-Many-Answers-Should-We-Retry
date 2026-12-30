"""Original prompt templates and offline request settings, without a model client."""
from hashlib import sha256
import re
if __package__:
    from .literal import CALL_MARK
else:
    from literal import CALL_MARK

CRUX, LCB = "CRUXEval-O", "LCB-Execution-v2"
CAP = {
    "ARC-Easy": 64, "ARC-Challenge": 64, "MMLU-Pro": 64, CRUX: 96, LCB: 96,
    "HumanEval+": 768, "MBPP+": 768, "Spider": 384, "BIRD": 384,
}
WEIGHTS_SHA256 = {
    "0.6B": "ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a",
    "4B": "f6f851777709861056efcdad3af01da38b31223a3ba26e61a4f8bf3a2195813a",
}


def wrap(q):return '<|im_start|>user\n'+q+'<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'


def tiebreak(dataset, item):
    return sha256(f"20261221|{dataset}|{item}".encode()).hexdigest()


def make_prompt(source, code, inputs):
    call = f"f({inputs})" if source == CRUX else inputs
    instruction = (
        "Predict the return value of the function call below using Python 3 semantics. "
        "Reason about the code without running it or using tools. "
    )
    if source == LCB:
        instruction += "Assume the usual Python standard library imports and typing names are available. "
    instruction += (
        "Return only the value as a single Python literal. Quote strings and use parentheses for tuples. "
        "Do not include an assertion, explanation, or Markdown.\n\nPython code:\n"
    )
    return instruction + code + CALL_MARK + call


def identifier(s):
    return s if re.fullmatch(r'[a-zA-Z_][a-zA-Z_0-9]*',s) else '"'+s.replace('"','""')+'"'


def schema(t):
    tables=t['table_names_original'];cols=t['column_names_original']
    primary={pos for c in t['primary_keys'] for pos in (c if isinstance(c,list) else [c])}
    def fq(i):
        table,k=cols[i]
        return identifier(tables[table])+'.'+identifier(k)
    lines=[]
    for j,tab in enumerate(tables):
        args=','.join(identifier(c[1])+('*' if k in primary else '') for k,c in enumerate(cols) if c[0]==j)
        lines.append(identifier(tab)+'('+args+')')
    if t['foreign_keys']:
        lines.append('Foreign keys: '+', '.join(fq(src)+'='+fq(dst) for src,dst in t['foreign_keys']))
    return '\n'.join(lines)


def choice_prompt(question, labels, options):
    choices = '\n'.join(a + '. ' + b for a, b in zip(labels, options))
    return ('Choose the best answer. Reply with only the option label and no explanation.\n'
            + question + '\n' + choices)


def code_prompt(header):
    return ('Complete the Python function below. Preserve the function name and signature. '
            'Return only the full runnable Python 3 solution including any imports. '
            'Do not include tests, explanations, or Markdown.\n\n' + header.strip())


def sql_prompt(source, table_data, question, evidence=None):
    prompt = ('Answer using one executable SQLite SELECT query. Return SQL only, without explanations '
              'or Markdown. Use only the schema below. Quote identifiers with spaces. * marks primary keys.'
              '\nSchema:\n' + schema(table_data) + '\n')
    if source == 'BIRD':
        prompt += 'Evidence: ' + str(evidence or '') + '\n'
    return prompt + 'Question: ' + question.strip() + '\nSQL:'


def completion_settings(dataset, item, user_text, *, sampled=False):
    """Build the greedy first pass or the batch of five sampled completions."""
    settings = dict(prompt=wrap(user_text), n_predict=CAP[dataset], temperature=0,
                    top_k=1, n_probs=5, post_sampling_probs=False, cache_prompt=False,
                    seed=20261221, stop=['<|im_end|>'])
    if sampled:
        offset = int(sha256(f'{dataset}|{item}'.encode()).hexdigest()[:8], 16) % 4_000_000_000
        settings.update(seed=offset + 101, temperature=.7, top_k=20, top_p=.8,
                        min_p=0., n_probs=0, n_cmpl=5)
    return settings
