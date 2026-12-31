"""Retain only allow-listed error classes, never commands, paths or prompt bodies."""
from agy_output import classify
def codes(data):
    text=str(data[-8192:]).lower()
    found=classify(text)
    for word,label in [('model unavailable','model_unavailable'),('quota_refresh_required','quota_refresh_required'),
                       ('fileexistserror','write_locked'),('copy_changed','copy_changed'),('materials_changed','materials_changed'),
                       ('quota_not_ready','quota_not_ready'),('calledprocesserror','preflight_failed'),('filenotfounderror','missing_file'),
                       ('permissionerror','permission_denied'),('timeoutexpired','timeout')]:
        if word in text:found.add(label)
    return sorted(found) or ['adapter_failed']
