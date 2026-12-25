"""Speech-only punctuation and numbers for the local B preset."""
import re


def paragraph_breaks(sentences):
    """Prefer full thoughts, keeping short lead-ins with the following sentence."""
    from narration_pace import spoken_syllables
    result = set()
    size = 0
    for i, s in enumerate(sentences):
        weight = spoken_syllables(s)
        if i and (size >= 62 or size >= 32 and size + weight > 115):
            result.add(i)
            size = 0
        size += weight
    return result


def number(s):
    from spoken_aliases import _small_integer_reading
    whole, dot, digits = s.partition(".")
    return _small_integer_reading(int(whole)) + ("点" + digits.translate(str.maketrans(
        "0123456789", "零一二三四五六七八九")) if dot else "")


def read_line(s):
    # Don't apply measurement rules inside identifiers, paths, decimal versions or URLs.
    start = r"(?<![a-zA-Z0-9_.+/\-])"
    s = re.sub(start+r"([0-9]{1,3}(?:\.[0-9]+)?)%(?![0-9A-Fa-f]{2})", lambda m:"百分之"+number(m[1]), s)
    s = re.sub(start+r"([0-9]{1,4}\.[0-9]+)\s*GB(?![A-Za-z0-9/]| *内存)",lambda m:number(m[1])+" G B",s)
    s = re.sub(start+r"([0-9]{1,4})B(?=级|[\s，。！？、]|$)",lambda m:number(m[1])+" B",s)
    s = re.sub(r"(?<![A-Za-z0-9_./-])MoE(?![a-zA-Z0-9_])","M O E",s)
    s = re.sub(r"(?<![A-Za-z0-9_./-])Claude(?![a-zA-Z0-9_.-]| +[A-Za-z0-9])","克劳德",s)
    s = re.sub(r"(?<![A-Za-z0-9_./-])Puli\s+([0-9]{1,2}\.[0-9]+)(?![0-9.])",lambda m:"普利"+number(m[1]),s)
    s = re.sub(r"(?<![A-Za-z0-9_./-])(Qwen|Apache|Glimmer) +([0-9]{1,2}(?:\.[0-9]+)?)(?![0-9.])",lambda m:m[1]+" "+number(m[2]),s)
    s = re.sub(r"(?<![0-9.])[-−]1、0、\+1(?![0-9.])","负一、零、正一",s)
    s = re.sub(r"([零一二三四五六七八九十]) +(?=[一二三四五六七八九十百]+ B\b)",r"\1，",s)
    s = re.sub(r"(?<=[\u4e00-\u9fff]) +(?=普利|克劳德|百分之|[一二三四五六七八九十]+ B级)", "", s)
    s = re.sub(r"(?<=普利[一二三四五六七八九]点[零一二三四五六七八九]) +(?=[\u4e00-\u9fff])","",s)
    s = re.sub(r"(?<=克劳德) +(?=[\u4e00-\u9fff])","",s)
    # Keep each version, size and unit together. Don't read a compact memory
    # comparison as one long decimal sequence.
    s = re.sub(r"(?<=GB) +(?=(?:压|降|缩|减|升|涨)到)", "，",s)
    s = re.sub(r"(?<=克劳德)(?=全系)", " ",s)
    s = re.sub(r"(?<=[\u4e00-\u9fff]) +(?=的(?:综合|水平))", "", s)
    s = re.sub(r" +([一二三四五六七八九十百]+) B +级",r"\1 B 级",s)
    # Mark the ends of introductory phrases and the start of contrasts.
    s = re.sub(r"(?<=[A-Za-z]) +(?=连续|正式|宣布|刚刚|首次|更省|更快)", "，",s)
    s = re.sub(r"(?<=模型)(?=普利|克劳德)", "，",s)
    s = re.sub(r"(?<=[一二三四五六七八九十零])(?=基于|直接挂上)", "，",s)
    s = re.sub(r"(?<=另一款)(?=基于)", "，",s)
    s = re.sub(r"(?<=压成) +(?=负)", "，",s)
    s = re.sub(r"(?<=手机)(?=也能)", "，",s)
    s = re.sub(r"(?<= B)，(?=体积|内存|价格|速度)", "。",s)
    s = re.sub(r"、(?=仅需|仅为|只要)|，(?=权重向)", "。",s)
    s = re.sub(r"(?<=运行时)(?=只需)|(?<=唯独)(?=明文)|(?<=调用)(?=更是)", "，",s)
    s = s.replace("很有意思：","很有意思，")
    # Give long clauses a sentence ending before a change of subject.
    return re.sub(r"([^。？！；]{16,}?)，(?=通过|同时|总体积|把未|工具调用|而最新|而另一|相比|不过|所以|但是|换句话说|接下来)",r"\1。",s)

