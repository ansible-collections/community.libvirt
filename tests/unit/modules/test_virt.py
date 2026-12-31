# -*- coding: utf-8 -*-
#
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import unittest

from ansible_collections.community.libvirt.plugins.module_utils.libvirt import VIRT_SUCCESS
from ansible_collections.community.libvirt.plugins.modules import virt
from ansible_collections.community.libvirt.tests.unit.compat import mock


class TestVirtPmsuspended(unittest.TestCase):
    """Test virt module handling of pmsuspended guests."""

    def _build_module(self, state=None, command=None, name='test-vm', check_mode=False):
        module = mock.Mock()
        module.check_mode = check_mode
        module.params = {
            'state': state,
            'autostart': None,
            'name': name,
            'command': command,
            'force': None,
            'flags': None,
            'uri': 'qemu:///system',
        }
        return module

    @mock.patch('ansible_collections.community.libvirt.plugins.modules.virt.LibvirtConnection')
    def test_pmwakeup_calls_conn_pmwakeup(self, mock_conn_cls):
        module = self._build_module(check_mode=False)
        mock_conn = mock_conn_cls.return_value
        mock_conn.pmwakeup.return_value = 0

        v = virt.Virt('qemu:///system', module)
        result = v.pmwakeup('test-vm')

        self.assertEqual(result, 0)
        mock_conn_cls.assert_called_once_with('qemu:///system', module)
        mock_conn.pmwakeup.assert_called_once_with('test-vm')

    @mock.patch('ansible_collections.community.libvirt.plugins.modules.virt.LibvirtConnection')
    def test_pmwakeup_check_mode_skips_connection(self, mock_conn_cls):
        module = self._build_module(check_mode=True)

        v = virt.Virt('qemu:///system', module)
        result = v.pmwakeup('test-vm')

        self.assertEqual(result, 0)
        mock_conn_cls.assert_not_called()

    @mock.patch('ansible_collections.community.libvirt.plugins.modules.virt.Virt')
    def test_core_state_running_wakes_pmsuspended_guest(self, mock_virt_cls):
        module = self._build_module(state='running', check_mode=False)
        mock_v = mock_virt_cls.return_value
        mock_v.status.return_value = 'pmsuspended'
        mock_v.pmwakeup.return_value = 0

        rc, res = virt.core(module)

        self.assertEqual(rc, VIRT_SUCCESS)
        self.assertEqual(res, {'changed': True, 'msg': 0})
        mock_v.status.assert_called_once_with('test-vm')
        mock_v.pmwakeup.assert_called_once_with('test-vm')
        mock_v.start.assert_not_called()
        mock_v.unpause.assert_not_called()

    @mock.patch('ansible_collections.community.libvirt.plugins.modules.virt.LibvirtConnection')
    def test_core_state_running_pmsuspended_check_mode(self, mock_conn_cls):
        module = self._build_module(state='running', check_mode=True)
        mock_conn = mock_conn_cls.return_value
        mock_conn.get_status.return_value = 'pmsuspended'

        rc, res = virt.core(module)

        self.assertEqual(rc, VIRT_SUCCESS)
        self.assertEqual(res, {'changed': True, 'msg': 0})
        mock_conn.get_status.assert_called_once_with('test-vm')
        mock_conn.pmwakeup.assert_not_called()
        mock_conn.create.assert_not_called()

    @mock.patch('ansible_collections.community.libvirt.plugins.modules.virt.Virt')
    def test_core_state_running_paused_unpauses(self, mock_virt_cls):
        module = self._build_module(state='running')
        mock_v = mock_virt_cls.return_value
        mock_v.status.return_value = 'paused'
        mock_v.unpause.return_value = 0

        rc, res = virt.core(module)

        self.assertEqual(rc, VIRT_SUCCESS)
        self.assertEqual(res, {'changed': True, 'msg': 0})
        mock_v.unpause.assert_called_once_with('test-vm')
        mock_v.pmwakeup.assert_not_called()
        mock_v.start.assert_not_called()

    @mock.patch('ansible_collections.community.libvirt.plugins.modules.virt.Virt')
    def test_core_state_running_shutdown_starts(self, mock_virt_cls):
        module = self._build_module(state='running')
        mock_v = mock_virt_cls.return_value
        mock_v.status.return_value = 'shutdown'
        mock_v.start.return_value = 0

        rc, res = virt.core(module)

        self.assertEqual(rc, VIRT_SUCCESS)
        self.assertEqual(res, {'changed': True, 'msg': 0})
        mock_v.start.assert_called_once_with('test-vm')
        mock_v.pmwakeup.assert_not_called()
        mock_v.unpause.assert_not_called()

    @mock.patch('ansible_collections.community.libvirt.plugins.modules.virt.Virt')
    def test_core_state_running_already_running_idempotent(self, mock_virt_cls):
        module = self._build_module(state='running')
        mock_v = mock_virt_cls.return_value
        mock_v.status.return_value = 'running'

        rc, res = virt.core(module)

        self.assertEqual(rc, VIRT_SUCCESS)
        self.assertEqual(res, {})
        mock_v.start.assert_not_called()
        mock_v.unpause.assert_not_called()
        mock_v.pmwakeup.assert_not_called()

    @mock.patch('ansible_collections.community.libvirt.plugins.modules.virt.LibvirtConnection')
    def test_core_command_status_pmsuspended(self, mock_conn_cls):
        module = self._build_module(command='status')
        mock_conn = mock_conn_cls.return_value
        mock_conn.get_status.return_value = 'pmsuspended'

        rc, res = virt.core(module)

        self.assertEqual(rc, VIRT_SUCCESS)
        self.assertEqual(res, {'status': 'pmsuspended'})
