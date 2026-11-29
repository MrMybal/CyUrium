"""Maintainer-only GitHub REST access; credentials stay in the local Git store."""
# SPDX-FileCopyrightText: 2026 Cyberalien
# SPDX-License-Identifier: GPL-3.0-only
import json
import os
import subprocess
import urllib.error
import urllib.parse
import urllib.request


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, url):
        result=super().redirect_request(request,fp,code,message,headers,url)
        if urllib.parse.urlparse(request.full_url).netloc!=urllib.parse.urlparse(url).netloc:
            result.remove_header('Authorization')
        return result


class GitHub:
    def __init__(self, authenticated=True):
        self.token=None
        if authenticated:
            result=subprocess.run(['git','credential','fill'],input='protocol=https\nhost=github.com\n\n',
                capture_output=True,text=True,env=dict(os.environ,GIT_TERMINAL_PROMPT='0'),timeout=20)
            fields=dict(line.split('=',1) for line in result.stdout.splitlines() if '=' in line)
            self.token=fields.get('password')
            if not self.token:raise RuntimeError('Configure local GitHub access through Git before publishing')
        self.opener=urllib.request.build_opener(SafeRedirect())

    def open(self,url,method='GET',data=None,headers=None):
        if url.startswith('/'):url='https://api.github.com'+url
        if urllib.parse.urlparse(url).hostname not in ('api.github.com','uploads.github.com'):
            raise ValueError('GitHub API URL required')
        options={'User-Agent':'CyUrium-local-release','Accept':'application/vnd.github+json',**(headers or {})}
        if self.token:options['Authorization']='Bearer '+self.token
        try:return self.opener.open(urllib.request.Request(url,data=data,headers=options,method=method),timeout=180)
        except urllib.error.HTTPError as error:raise RuntimeError('GitHub API HTTP '+str(error.code)) from None

    def json(self,url,method='GET',body=None):
        data=json.dumps(body).encode('utf-8') if body is not None else None
        with self.open(url,method,data,{'Content-Type':'application/json'}) as response:
            content=response.read()
        return json.loads(content) if content else None
