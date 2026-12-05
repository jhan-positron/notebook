#!/usr/bin/env python3
"""pr5666-review-20261130: post md/COMMENT.md as a conversation comment on tron PR 5666 (the answer to comment
7269929520, which asks why the place of the data changes the speed), then read it back and compare.

Words: tron = the inference program under test. PR = pull request. Conversation comment = a comment in the main
thread of the PR, not on a code line.
Usage: post_comment.py --dry-run | --post
Record: ../../results/pr5666-review-20261130/posted-comment.json
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RECORD = os.path.join(HERE, '..', '..', 'results', 'pr5666-review-20261130', 'posted-comment.json')
REPO, NUMBER, ASKED = 'positron-ai/tron', 5666, 7269929520


def api(args, payload=None):
    p = subprocess.run(['gh', 'api'] + args + (['--input', '-'] if payload is not None else []),
                       input=json.dumps(payload) if payload is not None else None, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f'gh api {args}: {p.stderr[:300]}')
    return json.loads(p.stdout)


def norm(text):
    return '\n'.join(line.rstrip() for line in text.replace('\r\n', '\n').strip().split('\n'))


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    if mode not in ('--dry-run', '--post'):
        raise SystemExit(__doc__)
    body = open(os.path.join(HERE, 'md', 'COMMENT.md'), encoding='utf-8').read().strip() + '\n'
    assert '@@' not in body and 100 < len(body) < 60000
    comments = api([f'repos/{REPO}/issues/{NUMBER}/comments', '--paginate'])
    ids = [c['id'] for c in comments]
    print(f'conversation comments on the PR: {ids}')
    assert ids == [ASKED], 'the PR has another conversation comment; read it before posting'
    print(f'text: {len(body)} chars "{body[:70].strip()}..."')
    if mode == '--dry-run':
        print('dry run: nothing sent')
        return
    made = api([f'repos/{REPO}/issues/{NUMBER}/comments', '-X', 'POST'], {'body': body})
    back = api([f'repos/{REPO}/issues/comments/{made["id"]}'])
    assert norm(back['body']) == norm(body), 'the stored text differs from the text sent'
    print(f'posted: comment {made["id"]} at {made["created_at"]}\n{made["html_url"]}')
    os.makedirs(os.path.dirname(RECORD), exist_ok=True)
    json.dump({'id': made['id'], 'url': made['html_url'], 'created_at': made['created_at']}, open(RECORD, 'w'), indent=1)


if __name__ == '__main__':
    main()
