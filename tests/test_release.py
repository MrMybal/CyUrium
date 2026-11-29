# SPDX-FileCopyrightText: 2026 Cyberalien
# SPDX-License-Identifier: GPL-3.0-only
import base64,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import cyinstaller_release as release

class CyInstallerReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.manifest=self.root/'cyinstaller.json'
        self.spec={'app':{'id':'mrmybal.cyurium'},'source':{'github':'MrMybal/CyUrium'},'signing':{'publisher_key':''}}
        self.manifest.write_text(json.dumps(self.spec),encoding='utf-8')
    def tearDown(self):self.temp.cleanup()
    def test_unsigned_production_package_refused_before_output(self):
        with self.assertRaisesRegex(ValueError,'public key pending'):
            release.package(self.root/'not-executed.exe',self.manifest,self.root/'payload',self.root/'out',self.root/'private.key')
        self.assertFalse((self.root/'out').exists())
    def test_private_key_inside_repository_refused(self):
        self.spec['signing']['publisher_key']='configured'
        self.manifest.write_text(json.dumps(self.spec),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'private publisher key outside'):
            release.package(self.root/'not-executed.exe',self.manifest,self.root/'payload',self.root/'out',release.ROOT/'private.key')
    def test_github_mode_refuses_a_signing_key(self):
        self.spec['signing']={'mode':'github'}
        self.manifest.write_text(json.dumps(self.spec),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'must not receive a signing key'):
            release.package(self.root/'not-executed.exe',self.manifest,self.root/'payload',self.root/'out',self.root/'private.key')
    def test_github_cannot_silently_replace_an_established_signing_identity(self):
        self.spec['signing']={'mode':'ed25519','publisher_key':'established'}
        self.manifest.write_text(json.dumps(self.spec),encoding='utf-8')
        before=self.manifest.read_bytes()
        with patch.object(release,'MANIFEST',self.manifest),self.assertRaises(SystemExit):
            release.main(['configure','--signing-mode','github'])
        self.assertEqual(self.manifest.read_bytes(),before)
    def test_configure_preserves_permanent_id_and_accepts_public_key_only(self):
        public='ed25519:'+base64.b64encode(bytes(range(32))).decode()
        key=self.root/'publisher.pub';key.write_text(public,encoding='utf-8')
        with patch.object(release,'MANIFEST',self.manifest):
            release.main(['configure','--public-key-file',str(key),'--repository','MrMybal/CyUrium'])
        saved=json.loads(self.manifest.read_text(encoding='utf-8'))
        self.assertEqual(saved['app']['id'],'mrmybal.cyurium')
        self.assertEqual(saved['signing']['publisher_key'],public)
    def test_version_validation_precedes_any_write(self):
        (self.root/'engine/host').mkdir(parents=True)
        cmake=self.root/'CMakeLists.txt';cmake.write_text('project(CyUrium VERSION 0.4.0 LANGUAGES CXX)\n',encoding='utf-8')
        (self.root/'engine/host/application.ini').write_text('[App]\nMissingVersion=true\n',encoding='utf-8')
        before=cmake.read_bytes()
        with patch.object(release,'ROOT',self.root),patch.object(release,'MANIFEST',self.manifest):
            with self.assertRaises(SystemExit):release.main(['configure','--version','0.4.1'])
        self.assertEqual(cmake.read_bytes(),before)

if __name__=='__main__':unittest.main()
