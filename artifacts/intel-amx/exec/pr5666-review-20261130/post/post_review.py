#!/usr/bin/env python3
"""pr5666-review-20261130: post the replies of review round 1 of tron PR 5666 as ONE GitHub review of kind
"comment": one reply in each of the two review threads, and the reply to the review summary as the review body.

Words: tron = the inference program under test. PR = pull request. Pending review = a GitHub review that only its
author sees until it is submitted. Thread = one inline review comment with its replies.
Method (the one of muse-glimmer/pr5022-post): create a pending review at the expected head, add the thread
replies, read the pending review back and compare every text with the text sent, then submit. On any failure
before the last step the pending review is deleted, and nothing was visible.

Usage: post_review.py <expected head commit, 40 characters> --dry-run | --post
Texts: md/T1.md (thread of comment 4735401998, the test coverage), md/T2.md (thread of comment 4735402010, the
key of the placement), md/REVIEW.md (the review body). Record: ../../results/pr5666-review-20261130/posted-review.json
"""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RECORD = os.path.join(HERE, '..', '..', 'results', 'pr5666-review-20261130', 'posted-review.json')
OWNER, REPO, NUMBER = 'positron-ai', 'tron', 5666
TARGETS = {'T1': 4735401998, 'T2': 4735402010}      # text -> first comment of its thread


def gql(query, variables):
    p = subprocess.run(['gh', 'api', 'graphql', '--input', '-'],
                       input=json.dumps({'query': query, 'variables': variables}), capture_output=True, text=True)
    try:
        out = json.loads(p.stdout)
    except ValueError:
        raise RuntimeError(f'gh api graphql: exit {p.returncode}: {p.stdout[:300]} {p.stderr[:300]}')
    if p.returncode != 0 or out.get('errors'):
        raise RuntimeError(f'GraphQL error: {json.dumps(out.get("errors"))[:600]} {p.stderr[:300]}')
    return out['data']


def norm(text):
    return '\n'.join(line.rstrip() for line in text.replace('\r\n', '\n').strip().split('\n'))


def main():
    if len(sys.argv) != 3 or len(sys.argv[1]) != 40 or sys.argv[2] not in ('--dry-run', '--post'):
        raise SystemExit(__doc__)
    expect_head, mode = sys.argv[1], sys.argv[2]
    bodies = {c: open(os.path.join(HERE, 'md', c + '.md'), encoding='utf-8').read().strip() + '\n'
              for c in list(TARGETS) + ['REVIEW']}
    for c, b in bodies.items():
        assert '@@' not in b and 100 < len(b) < 60000, f'{c}: placeholder or unexpected length'
    state = gql('''query($owner: String!, $repo: String!, $number: Int!) {
      viewer { login }
      repository(owner: $owner, name: $repo) { pullRequest(number: $number) {
        id headRefOid state
        reviews(first: 100) { totalCount nodes { databaseId state author { login } } }
        comments(first: 100) { totalCount }
        reviewThreads(first: 100) { totalCount nodes { id isResolved
          comments(first: 50) { totalCount nodes { databaseId } } } }
      } } }''', {'owner': OWNER, 'repo': REPO, 'number': NUMBER})
    viewer = state['viewer']['login']
    pr = state['repository']['pullRequest']
    assert pr['state'] == 'OPEN' and pr['headRefOid'] == expect_head, f'PR state or head changed: {pr["state"]} {pr["headRefOid"]}'
    assert not [r for r in pr['reviews']['nodes'] if r['author']['login'] == viewer and r['state'] == 'PENDING'], 'a pending review exists'
    print(f'viewer {viewer}; head {pr["headRefOid"][:10]}; reviews {pr["reviews"]["totalCount"]}; '
          f'threads {pr["reviewThreads"]["totalCount"]}; conversation comments {pr["comments"]["totalCount"]}')
    # A new review, thread or conversation comment since the texts were written must be read first.
    assert pr['reviews']['totalCount'] == 1, 'the PR has a new review; read it before posting'
    assert pr['reviewThreads']['totalCount'] == 2, 'the PR has a new review thread; read it before posting'
    assert pr['comments']['totalCount'] == 1, 'the PR has a new conversation comment; read it before posting'
    threads = {t['comments']['nodes'][0]['databaseId']: t for t in pr['reviewThreads']['nodes']}
    plan = []
    for c, first in TARGETS.items():
        t = threads[first]
        assert t['comments']['totalCount'] == 1, f'{c}: the thread has new comments ({t["comments"]["totalCount"]}); read them first'
        plan.append((c, first, t['id'], bodies[c]))
        print(f'  {c} r{first} {t["id"]} {len(bodies[c])} chars "{bodies[c][:70].strip()}..."')
    print(f'  REVIEW body {len(bodies["REVIEW"])} chars "{bodies["REVIEW"][:70].strip()}..."')
    if mode == '--dry-run':
        print('dry run: nothing sent')
        return
    review = gql('''mutation($pr: ID!, $oid: GitObjectID!) {
      addPullRequestReview(input: {pullRequestId: $pr, commitOID: $oid}) { pullRequestReview { id state } } }''',
                 {'pr': pr['id'], 'oid': expect_head})['addPullRequestReview']['pullRequestReview']
    rid = review['id']
    try:
        sent = {}
        for c, first, tid, b in plan:
            com = gql('''mutation($review: ID!, $thread: ID!, $body: String!) {
              addPullRequestReviewThreadReply(input: {pullRequestReviewId: $review, pullRequestReviewThreadId: $thread, body: $body}) {
                comment { databaseId } } }''', {'review': rid, 'thread': tid, 'body': b})['addPullRequestReviewThreadReply']['comment']
            sent[first] = {'text': c, 'comment': com['databaseId']}
            time.sleep(0.7)
        back = gql('''query($id: ID!) { node(id: $id) { ... on PullRequestReview { state
              comments(first: 100) { totalCount nodes { databaseId body replyTo { databaseId } } } } } }''', {'id': rid})['node']
        assert back['state'] == 'PENDING' and back['comments']['totalCount'] == len(plan)
        for n in back['comments']['nodes']:
            c = sent[n['replyTo']['databaseId']]['text']
            assert norm(n['body']) == norm(bodies[c]), f'{c}: the stored text differs from the text sent'
        done = gql('''mutation($review: ID!, $body: String!) {
          submitPullRequestReview(input: {pullRequestReviewId: $review, event: COMMENT, body: $body}) {
            pullRequestReview { databaseId state url submittedAt body } } }''',
                   {'review': rid, 'body': bodies['REVIEW']})['submitPullRequestReview']['pullRequestReview']
        assert norm(done['body']) == norm(bodies['REVIEW']), 'the stored review body differs from the text sent'
    except BaseException as err:
        print(f'FAILED: {err}\ndeleting the pending review {rid}')
        try:
            gql('mutation($id: ID!) { deletePullRequestReview(input: {pullRequestReviewId: $id}) { pullRequestReview { id } } }', {'id': rid})
            print('pending review deleted; nothing is visible on GitHub')
        except Exception as err2:
            print(f'could NOT delete the pending review: {err2}')
        raise SystemExit(1)
    print(f'submitted: review {done["databaseId"]} state {done["state"]} at {done["submittedAt"]}\n{done["url"]}')
    os.makedirs(os.path.dirname(RECORD), exist_ok=True)
    json.dump({'review': {k: v for k, v in done.items() if k != 'body'}, 'replies': sent, 'head': expect_head},
              open(RECORD, 'w'), indent=1)


if __name__ == '__main__':
    main()
