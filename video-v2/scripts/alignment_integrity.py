"""Reject timestamps invented for a phrase absent from the existing alignment.

Reuses the mandatory alignment transcript. It does not run another recognizer,
certify pronunciation, or reinstate a whole-file ASR score gate.
"""
import difflib
import re


def unsupported_phrases(reference, transcript):
    if not reference or not transcript:
        return []
    findings = []
    for tag, a, b, c, d in difflib.SequenceMatcher(None, reference, transcript, autojunk=False).get_opcodes():
        missing = reference[a:b]
        # A long deleted Chinese phrase has no observed timing. Short phonetic
        # variants, model names and substitutions stay diagnostic under policy 3.
        if tag == 'delete' and len(re.findall(r'[\u4e00-\u9fff]', missing)) >= 6:
            findings.append({'referenceStart': a, 'referenceEnd': b, 'text': missing})
    return findings


def boundary_errors(boundaries):
    return ['No observed audio timing for phrase: ' + f['text'] +
            '; inspect/repair the affected chunk and realign, never copy a neighbour timestamp.'
            for f in unsupported_phrases(boundaries.get('referenceText', ''),
                (boundaries.get('asr') or {}).get('text', ''))]
