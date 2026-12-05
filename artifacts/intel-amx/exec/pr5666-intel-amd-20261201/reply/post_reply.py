#!/usr/bin/env python3
"""pr5666-intel-amd-20261201 (copy of exec/pr5666-hugepage-20261130/post_reply.py with the ids of this reply): post
reply.md as a conversation comment on tron PR 5666, then read it back and compare.

The text answers comment 7321862151 (jhan-positron, 2026-12-01 18:56 UTC), which asks for a measurement that the
same data lie at different memory locations on the Intel and on the AMD machine, and whether the Intel location is
a faster one.

Words: tron = the inference program under test. PR = pull request. Conversation comment = a comment in the main
thread of the PR, not on a code line.
Usage: post_reply.py --dry-run | --render | --post
  --dry-run  checks the PR state and the text, sends nothing
  --render   sends the text to the GitHub markdown endpoint and writes the HTML to render.html (nothing is posted)
  --post     posts the comment, reads it back, and writes posted-reply.json
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RECORD = os.path.join(HERE, 'posted-reply.json')
REPO, NUMBER = 'positron-ai/tron', 5666
# The conversation comments that were read before this text was written. Any other comment must be read first.
KNOWN = [7269929520, 7287267187, 7294790709, 7296135311, 7296352853, 7297375527, 7321713778, 7321862151]
ASKED, ASKED_EDITED = 7321862151, '2026-12-01T18:56:49Z'
HEAD = '31d665ab9070994a9609f86e9a5e716006d9bfc9'
REVIEWS = [6107404557, 6117674027]


def api(args, payload=None):
    p = subprocess.run(['gh', 'api'] + args + (['--input', '-'] if payload is not None else []),
                       input=json.dumps(payload) if payload is not None else None, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f'gh api {args}: {p.stderr[:300]}')
    return json.loads(p.stdout) if p.stdout.strip().startswith(('{', '[')) else p.stdout


def norm(text):
    return '\n'.join(line.rstrip() for line in text.replace('\r\n', '\n').strip().split('\n'))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    if mode not in ('--dry-run', '--render', '--post'):
        raise SystemExit(__doc__)
    body = open(os.path.join(HERE, 'reply.md'), encoding='utf-8').read().strip() + '\n'
    assert '@' not in body, 'an @ in the text would notify a GitHub account'
    assert 100 < len(body) < 60000
    if mode == '--render':
        html = api(['markdown', '-X', 'POST'], {'text': body, 'mode': 'gfm', 'context': REPO})
        open(os.path.join(HERE, 'render.html'), 'w', encoding='utf-8').write(html)
        print(f'render.html: {len(html)} chars, {html.count("<table")} tables, {html.count("<details")} details, '
              f'{html.count("<pre")} code blocks, {html.count("<h3")} headings')
        return
    if os.path.exists(RECORD):
        raise SystemExit(f'{RECORD} exists: the reply is already posted')
    comments = api([f'repos/{REPO}/issues/{NUMBER}/comments', '--paginate'])
    ids = [c['id'] for c in comments]
    print(f'conversation comments on the PR: {ids}')
    assert ids == KNOWN, 'the PR has another conversation comment; read it before posting'
    asked = [c for c in comments if c['id'] == ASKED][0]
    print(f'the comment to answer was last edited at {asked["updated_at"]}')
    assert asked['updated_at'] == ASKED_EDITED, 'the comment was edited after it was read'
    pr = api([f'repos/{REPO}/pulls/{NUMBER}'])
    assert pr['head']['sha'] == HEAD and pr['state'] == 'open', 'the PR head or state changed'
    reviews = api([f'repos/{REPO}/pulls/{NUMBER}/reviews'])
    assert [r['id'] for r in reviews] == REVIEWS, 'the PR has a new review; read it before posting'
    print(f'text: {len(body)} chars, {len(body.split())} words, starts "{body[:60].strip()}..."')
    if mode == '--dry-run':
        print('dry run: nothing sent')
        return
    made = api([f'repos/{REPO}/issues/{NUMBER}/comments', '-X', 'POST'], {'body': body})
    back = api([f'repos/{REPO}/issues/comments/{made["id"]}'])
    assert norm(back['body']) == norm(body), 'the stored text differs from the text sent'
    print(f'posted: comment {made["id"]} at {made["created_at"]}\n{made["html_url"]}')
    json.dump({'id': made['id'], 'url': made['html_url'], 'created_at': made['created_at']}, open(RECORD, 'w'), indent=1)


if __name__ == '__main__':
    main()
