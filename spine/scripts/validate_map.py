#!/usr/bin/env python3
"""
validate_map.py — يتحقق من سلامة خريطة مهام مبنية وفق مخطط Spine.

الاستخدام:
    python3 validate_map.py <path/to/SPINE_MAP.md>

يفحص:
  - كل مرحلة لها عنوان بصيغة "## المرحلة N: العنوان — رمز_الحالة"
    (رمز الحالة أحد: 🔲 🔄 ✅ ⛔) وتعليق HTML مباشرة بعده يحمل
    id / depends_on / feeds / conflicts_with.
  - depends_on / feeds / conflicts_with تشير فقط إلى معرّفات مراحل معرَّفة فعلاً.
  - لا حلقات (cycles) في رسم التبعية depends_on.
  - تناسق depends_on/feeds بين طرفي كل علاقة (تحذير لا خطأ قاطع).
  - كل مرحلة تحوي: **الهدف:**، **معيار الاكتمال**، مهمة واحدة على الأقل
    بصيغة "- [ ]" أو "- [x]"، وخطة تنفيذ بخطوة مرقّمة واحدة على الأقل.
  - لا مرحلة ✅ بينما إحدى تبعياتها (depends_on) ليست ✅ فعلياً.
  - لا مرحلة ✅ يحتوي نصّها على عبارة "يحتاج تأكيد" (عنصر غير محسوم بعد).
  - تحذير إرشادي (لا يُفشل الفحص) عند هدف أو معيار اكتمال أقصر من حدّ أدنى معقول
    للوضوح — يفحص الشكل فقط، لا بديل عن اختبار النقل في SKILL.md.

يطبع تقريراً بالأخطاء (❌) والتحذيرات (⚠️)، ويخرج برمز 1 عند وجود أي خطأ،
أو 0 إن نجح الفحص (التحذيرات وحدها لا تُفشل الخروج).
"""

import re
import sys
from pathlib import Path

PHASE_HEADING_RE = re.compile(
    r'^##\s*المرحلة\s+(\d+)\s*:\s*(.+?)\s*—\s*(🔲|🔄|✅|⛔)\s*$',
    re.MULTILINE,
)

META_RE = re.compile(
    r'<!--\s*id:\s*(\d+)\s*'
    r'depends_on:\s*\[([^\]]*)\]\s*'
    r'feeds:\s*\[([^\]]*)\]\s*'
    r'conflicts_with:\s*\[([^\]]*)\]\s*-->',
    re.DOTALL,
)

STATUS_NAMES = {'🔲': 'لم تبدأ', '🔄': 'قيد التنفيذ', '✅': 'مكتملة', '⛔': 'محظورة'}


def parse_id_list(raw):
    raw = raw.strip()
    if not raw:
        return []
    return [int(x.strip()) for x in raw.split(',') if x.strip()]


def parse_phases(text):
    """يُرجع (phases, errors) بمطابقة كل عنوان مرحلة مع أقرب تعليق بيانات يليه."""
    headings = list(PHASE_HEADING_RE.finditer(text))
    phases = []
    errors = []

    for i, h in enumerate(headings):
        heading_id = int(h.group(1))
        title = h.group(2).strip()
        status_emoji = h.group(3)
        body_start = h.end()
        body_end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
        body = text[body_start:body_end]

        meta_match = META_RE.search(body)
        if not meta_match:
            errors.append(
                f"❌ المرحلة {heading_id} ({title}): لا يوجد تعليق بيانات صحيح "
                f"(id/depends_on/feeds/conflicts_with) مباشرة بعد العنوان."
            )
            continue

        meta_id = int(meta_match.group(1))
        depends_on = parse_id_list(meta_match.group(2))
        feeds = parse_id_list(meta_match.group(3))
        conflicts_with = parse_id_list(meta_match.group(4))

        if meta_id != heading_id:
            errors.append(
                f"❌ المرحلة {heading_id} ({title}): معرّف العنوان ({heading_id}) "
                f"لا يطابق معرّف التعليق ({meta_id})."
            )

        phases.append({
            'id': heading_id,
            'title': title,
            'status': status_emoji,
            'depends_on': depends_on,
            'feeds': feeds,
            'conflicts_with': conflicts_with,
            'body': body,
        })

    return phases, errors


def check_required_sections(phase):
    errs = []
    body = phase['body']
    pid, title = phase['id'], phase['title']
    if '**الهدف:**' not in body:
        errs.append(f"❌ المرحلة {pid} ({title}): لا يوجد سطر **الهدف:**.")
    if '**معيار الاكتمال' not in body:
        errs.append(f"❌ المرحلة {pid} ({title}): لا يوجد سطر **معيار الاكتمال**.")
    if not re.search(r'^-\s*\[[ xX]\]', body, re.MULTILINE):
        errs.append(f"❌ المرحلة {pid} ({title}): لا توجد أي مهمة بصيغة '- [ ]' أو '- [x]'.")
    if '**خطة التنفيذ' not in body or not re.search(r'^\d+\.\s', body, re.MULTILINE):
        errs.append(f"❌ المرحلة {pid} ({title}): لا توجد **خطة التنفيذ** بخطوات مرقّمة.")
    return errs


def check_references(phases):
    ids = {p['id'] for p in phases}
    errs = []
    for p in phases:
        for field in ('depends_on', 'feeds', 'conflicts_with'):
            for ref in p[field]:
                if ref not in ids:
                    errs.append(
                        f"❌ المرحلة {p['id']} ({p['title']}): {field} تشير إلى "
                        f"مرحلة غير موجودة ({ref})."
                    )
    return errs


def check_symmetry(phases):
    warnings = []
    by_id = {p['id']: p for p in phases}
    for p in phases:
        for dep in p['depends_on']:
            other = by_id.get(dep)
            if other and p['id'] not in other['feeds']:
                warnings.append(
                    f"⚠️ المرحلة {p['id']} تقول أنها depends_on {dep}، لكن المرحلة "
                    f"{dep} لا تذكر {p['id']} في feeds."
                )
    return warnings


def check_cycles(phases):
    graph = {p['id']: p['depends_on'] for p in phases}
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {pid: WHITE for pid in graph}
    errs = []

    def dfs(node, path):
        color[node] = GRAY
        path.append(node)
        for neighbor in graph.get(node, []):
            if neighbor not in color:
                continue
            if color[neighbor] == GRAY:
                cycle = path[path.index(neighbor):] + [neighbor]
                errs.append("❌ حلقة تبعية مكتشَفة: " + " → ".join(map(str, cycle)))
            elif color[neighbor] == WHITE:
                dfs(neighbor, path)
        path.pop()
        color[node] = BLACK

    for pid in graph:
        if color[pid] == WHITE:
            dfs(pid, [])
    return errs


MIN_CLARITY_LEN = 20

GOAL_TEXT_RE = re.compile(r'\*\*الهدف[^*\n]*\*\*\s*(.+)')
DOD_TEXT_RE = re.compile(r'\*\*معيار الاكتمال[^*\n]*\*\*\s*(.+)')


def check_vagueness_heuristics(phases):
    """تحذير إرشادي لا حكم قاطع: سطر هدف أو معيار اكتمال أقصر من حدّ أدنى معقول
    غالباً علامة على صياغة غامضة ("تحسين الأداء" ونحوها). الطول لا يضمن الجودة —
    هذا فقط يلتقط الحالات الأوضح؛ اختبار النقل في SKILL.md هو الحكم الحقيقي."""
    warnings = []
    for p in phases:
        goal_match = GOAL_TEXT_RE.search(p['body'])
        if goal_match and len(goal_match.group(1).strip()) < MIN_CLARITY_LEN:
            warnings.append(
                f"⚠️ المرحلة {p['id']} ({p['title']}): سطر الهدف قصير جداً "
                f"({len(goal_match.group(1).strip())} حرفاً) — راجعه، قد يكون غامضاً."
            )
        dod_match = DOD_TEXT_RE.search(p['body'])
        if dod_match and len(dod_match.group(1).strip()) < MIN_CLARITY_LEN:
            warnings.append(
                f"⚠️ المرحلة {p['id']} ({p['title']}): سطر معيار الاكتمال قصير جداً "
                f"({len(dod_match.group(1).strip())} حرفاً) — راجعه، قد لا يكون قابلاً للتحقق فعلياً."
            )
    return warnings


def check_unresolved_confirmations(phases):
    """مرحلة مُغلَقة (✅) لا يجوز أن تحوي عنصراً ما زال 'يحتاج تأكيد' — هذا تناقض:
    لا يمكن اعتبار العمل مكتملاً وفيه قاعدة أو سابقة لم تُحسَم بعد."""
    errs = []
    for p in phases:
        if p['status'] == '✅' and 'يحتاج تأكيد' in p['body']:
            errs.append(
                f"❌ المرحلة {p['id']} ({p['title']}) مُعلَّمة ✅ لكن جسمها يحتوي "
                f"على عبارة \"يحتاج تأكيد\" — عنصر غير محسوم لا يجوز إغلاق المرحلة قبل حسمه."
            )
    return errs


def check_premature_completion(phases):
    errs = []
    by_id = {p['id']: p for p in phases}
    for p in phases:
        if p['status'] == '✅':
            for dep in p['depends_on']:
                other = by_id.get(dep)
                if other and other['status'] != '✅':
                    errs.append(
                        f"❌ المرحلة {p['id']} ({p['title']}) مُعلَّمة ✅ لكن تبعيتها "
                        f"{dep} ({other['title']}) حالتها "
                        f"{STATUS_NAMES.get(other['status'], other['status'])} وليست مكتملة."
                    )
    return errs


def main():
    if len(sys.argv) != 2:
        print("الاستخدام: python3 validate_map.py <path/to/SPINE_MAP.md>")
        sys.exit(1)

    path = Path(sys.argv[1])
    if not path.exists():
        print(f"❌ الملف غير موجود: {path}")
        sys.exit(1)

    text = path.read_text(encoding='utf-8')
    phases, parse_errors = parse_phases(text)

    if not phases:
        print(
            "❌ لم يتم العثور على أي مرحلة بالصيغة المتوقعة "
            "(## المرحلة N: العنوان — رمز الحالة)."
        )
        sys.exit(1)

    all_errors = list(parse_errors)
    all_warnings = []

    for p in phases:
        all_errors.extend(check_required_sections(p))

    all_errors.extend(check_references(phases))
    all_errors.extend(check_cycles(phases))
    all_errors.extend(check_premature_completion(phases))
    all_errors.extend(check_unresolved_confirmations(phases))
    all_warnings.extend(check_symmetry(phases))
    all_warnings.extend(check_vagueness_heuristics(phases))

    print(f"عدد المراحل المكتشَفة: {len(phases)}\n")

    if all_errors:
        print(f"❌ أخطاء ({len(all_errors)}):")
        for e in all_errors:
            print(f"  {e}")
    else:
        print("✅ لا أخطاء بنيوية.")

    if all_warnings:
        print(f"\n⚠️ تحذيرات ({len(all_warnings)}):")
        for w in all_warnings:
            print(f"  {w}")

    print()
    if all_errors:
        print("❌ النتيجة: الخريطة تحتاج إصلاحاً قبل المتابعة.")
        sys.exit(1)
    else:
        print("✅ النتيجة: الخريطة سليمة بنيوياً.")
        sys.exit(0)


if __name__ == "__main__":
    main()
