"""Platform-ready titles chosen by the editor, independently of narration approval."""
import re

POLICY_VERSION = 2
# Conservative project budgets, not claims about every platform upload interface.
DOUYIN_TITLE_BUDGET = 30
BILIBILI_TITLE_BUDGET = 60
DOUYIN_COPY_BUDGET = 55
UNCERTAINTY = re.compile(r'或将|疑似|被曝|据传|传闻|消息称|预测|预告|据.{1,24}(?:报道|透露|爆料)')


def validate_auto_titles(record, *, selected_text=None, douyin_copy=None, bilibili_title=None):
    errors = []
    if not isinstance(record, dict) or record.get('policyVersion') != POLICY_VERSION:
        return ['Title policy 2 requires a current automatic selection record.']
    if record.get('selectedBy') not in ('ai-auto', 'user'):
        errors.append('Choose titles internally (selectedBy=ai-auto); do not ask the user to choose.')
    if record.get('selectedBy') == 'user' and not str(record.get('userInstruction', '')).strip():
        errors.append('A user title override needs the actual instruction.')
    if not isinstance(record.get('containsRumor'), bool):
        errors.append('Declare containsRumor for the facts included in the chosen platform titles.')
    candidates = record.get('titleCandidates', record.get('candidates', []))
    if isinstance(candidates, list) and any(isinstance(c, dict) and c.get('selected') is True and c.get('containsRumor') is True for c in candidates) and record.get('containsRumor') is not True:
        errors.append('The chosen rumor title cannot be declared confirmed in the platform record.')
    platforms = record.get('platformTitles')
    if not isinstance(platforms, dict):
        return errors + ['platformTitles needs douyin and bilibili strings.']
    for platform, budget in (('douyin', DOUYIN_TITLE_BUDGET), ('bilibili', BILIBILI_TITLE_BUDGET)):
        value = platforms.get(platform)
        if not isinstance(value, str) or not value.strip():
            errors.append(f'{platform} title is empty.')
            continue
        if '\n' in value or '#' in value or value != value.strip():
            errors.append(f'{platform} title must be one clean line, without hashtags.')
        if len(value) > budget:
            errors.append(f'{platform} title has {len(value)} characters; rewrite it within {budget}, do not truncate.')
        if record.get('containsRumor') is True and not UNCERTAINTY.search(value):
            errors.append(f'{platform} title dropped the rumor attribution/uncertainty.')
    if selected_text is not None and platforms.get('douyin') != selected_text:
        errors.append('Selected title must equal platformTitles.douyin.')
    if bilibili_title is not None and platforms.get('bilibili') != bilibili_title:
        errors.append('BILIBILI_TITLE differs from the reviewed platform title.')
    if douyin_copy is not None:
        value = str(douyin_copy)
        # A structured publish copy keeps title, description and tags in separate sections.
        if '【标题】' in value:
            value = value.split('【标题】', 1)[1].split('【', 1)[0].strip()
        else:
            value = value.splitlines()[0].strip() if value.splitlines() else ''
        if not value.startswith(str(platforms.get('douyin', ''))):
            errors.append('DOUYIN_COPY must begin with the reviewed douyin title.')
        if len(value) > DOUYIN_COPY_BUDGET:
            errors.append('Douyin title plus inline hashtags exceeds the project 55-character budget; move tags to their section.')
    return errors
