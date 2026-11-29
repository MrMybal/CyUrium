# SPDX-FileCopyrightText: 2026 Cyberalien
# SPDX-License-Identifier: GPL-3.0-only
"""Public identity and protected real browser MCP; optional CyMCPHub inventory."""
import json
import os
import re
from pathlib import Path
import subprocess
import urllib.error
import urllib.request
from automation_support import Browser, ROOT, read_session


def exchange(url, body=None, headers=None):
    request = urllib.request.Request(url, None if body is None else json.dumps(body).encode(),
                                     {'Content-Type': 'application/json', **(headers or {})})
    try:
        response = urllib.request.urlopen(request, timeout=10)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        raw = response.read().decode()
        return response.status, response.headers, json.loads(raw) if raw else None


def main():
    checks = []
    app_version = re.search(r'project\(CyUrium VERSION ([0-9.]+)', (ROOT/'CMakeLists.txt').read_text(encoding='utf-8'))[1]
    hub = os.environ.get('CYURIUM_TEST_MCP_HUB')
    hub_result = 'not requested; set CYURIUM_TEST_MCP_HUB to CyMCPHubMcp.exe'
    for control in (True, False):
        # Preserve encrypted, explicitly selected SDK options as well as browser rights.
        options = {'compact_tools': False, 'external_assistant': False, 'discovery_threshold': 27}
        with Browser(control=control, options=options) as browser:
            connection = read_session(browser.profile/'sdk/connection.bin')
            base = connection['url'].removesuffix('/v1')
            code, headers, identity = exchange(base+'/.well-known/cymcp')
            assert code == 200 and headers['Cache-Control'] == 'no-store'
            assert identity == {'protocol': 'mcp', 'path': '/mcp', 'name': 'CyUrium',
                                'version': app_version, 'requiresToken': True}, identity
            assert connection['secret'] not in json.dumps(identity)
            probe = subprocess.run([str(ROOT/'build/win32-release/cyurium_mcp_discovery_tests.exe'),base+'/mcp'],
                                   capture_output=True, text=True, encoding='utf-8', timeout=25, check=True)
            found = json.loads(probe.stdout)
            assert found == {'status': 'authentication_required', 'name': 'CyUrium',
                             'version': app_version, 'advertised': True}, found
            init = {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {
                'protocolVersion': '2025-11-25', 'capabilities': {},
                'clientInfo': {'name': 'CyUrium integration fixture', 'version': '1'}}}
            assert exchange(base+'/mcp', init)[0] == 401
            assert exchange(base+'/v1', {'method': 'pair', 'key': 'a'*64})[0] == 401
            assert exchange(base+'/mcp', init, {'Authorization': 'Bearer invalid'})[0] == 401
            assert exchange(base+'/.well-known/cymcp', headers={'Origin': 'https://example.org'})[0] == 403
            authenticated = {'Authorization': 'Bearer '+connection['secret'],
                             'MCP-Protocol-Version': '2025-11-25', 'Accept': 'application/json, text/event-stream'}
            code, headers, reply = exchange(base+'/mcp', init, authenticated)
            assert code == 200 and 'result' in reply, reply
            authenticated['Mcp-Session-Id'] = headers['Mcp-Session-Id']

            def tool(name, args=None):
                code, _, value = exchange(base+'/mcp', {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call',
                                          'params': {'name': name, 'arguments': args or {}}}, authenticated)
                assert code == 200 and 'result' in value, (code, value)
                return value['result']

            assert tool('browser_state')['structuredContent']['windows']
            added = tool('bookmarks_add', {'title': 'Protected MCP discovery fixture',
                                         'url': 'https://example.org/protected-mcp'})
            assert added.get('isError', False) == (not control), added
            bookmarks = browser.invoke('bookmarks_list')['items']
            assert any(row['title'] == 'Protected MCP discovery fixture' for row in bookmarks) == control
            assert tool('settings_set', {'sdk_enabled': True}).get('isError', False)
            assert exchange(base+'/v1', {'method': 'invoke', 'name': 'browser_state'}, authenticated)[0] == 403
            assert exchange(base+'/mcp', {'method': 'pair', 'key': 'a'*64}, authenticated)[0] == 400
            job = browser.cli('jobs', 'submit', 'browser_state')
            assert tool('jobs_get', {'id': job['id']}).get('isError', False), 'Root MCP must not steal a named client job'
            assert read_session(browser.profile/'sdk/options.bin') == options
            # Restart the same profile to verify that no migration relaxes its permissions.
            browser.stop();browser.start()
            assert read_session(browser.profile/'sdk/options.bin') == options
            refused = browser.invoke('bookmarks_add', {'title': 'Restart protection fixture',
                                      'url': 'https://example.org/restart'}, expected=0 if control else 4)
            checks.append(('control' if control else 'read-only')+': identity, native probe, auth, business call, isolation, saved options and restart')
            if control and hub:
                connection = read_session(browser.profile/'sdk/connection.bin')
                base = connection['url'].removesuffix('/v1')
                environment = dict(os.environ)
                isolated = browser.profile/'hub';isolated.mkdir()
                for name in ('APPDATA', 'LOCALAPPDATA', 'USERPROFILE', 'HOME', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME'):
                    environment[name] = str(isolated)
                result = subprocess.run([hub, '--workspace', str(isolated), '--list'], capture_output=True,
                                        text=True, encoding='utf-8', timeout=90, check=True, env=environment)
                entries = json.loads(result.stdout)['servers']
                at_port = [entry for entry in entries if entry.get('connection', {}).get('url') == base+'/mcp']
                matches = [entry for entry in entries if entry.get('name') == 'CyUrium'
                           and entry.get('connection', {}).get('url') == base+'/mcp']
                assert matches, ('CyMCPHub did not identify this protected CyUrium listener',
                                 [{key: entry.get(key) for key in ('name','status','serverName','serverVersion')} for entry in at_port])
                assert all(entry['status'] == 'authentication_required' for entry in matches), matches
                hub_result = 'CyMCPHub identified the live protected CyUrium port as authentication required'
    print(json.dumps({'passed': True, 'sdk': '0.7.5', 'applicationFreeEnabled': False,
                      'checks': checks, 'hub': hub_result}, indent=2))


if __name__ == '__main__':main()
