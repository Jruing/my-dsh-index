import json, os, urllib.request, datetime

INDEX = 'index.json'

def gh_api(url, token):
    headers = {'User-Agent': 'dsh-index-bot', 'Accept': 'application/vnd.github+json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode('utf-8'))

def parse_owner_repo(url):
    s = url.replace('https://github.com/', '').replace('.git', '').strip('/')
    parts = s.split('/')
    return (parts[0], parts[1]) if len(parts) >= 2 else (None, None)

def main():
    token = os.environ.get('GITHUB_TOKEN')
    with open(INDEX, 'r', encoding='utf-8') as f:
        data = json.load(f)

    changed = False
    for plugin in data.get('plugins', []):
        for ver in plugin.get('versions', []):
            src = ver.get('source', {})
            if src.get('type') != 'git':
                continue
            owner, repo = parse_owner_repo(src.get('url', ''))
            if not owner:
                continue
            api = 'https://api.github.com/repos/%s/%s/commits/main' % (owner, repo)
            try:
                info = gh_api(api, token)
            except Exception as e:
                print('skip %s/%s: %s' % (owner, repo, e))
                continue
            sha = info.get('sha', '')
            date_str = info.get('commit', {}).get('committer', {}).get('date', '')
            new_ts = 0
            if date_str:
                dt = datetime.datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                new_ts = int(dt.timestamp())
            if sha and src.get('commit') != sha:
                src['commit'] = sha
                changed = True
                print('update %s commit -> %s' % (plugin.get('name'), sha))
            if new_ts and ver.get('publishTimestamp') != new_ts:
                ver['publishTimestamp'] = new_ts
                changed = True

    if changed:
        with open(INDEX, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write('\n')
        print('index.json updated')
    else:
        print('no changes')

if __name__ == '__main__':
    main()
