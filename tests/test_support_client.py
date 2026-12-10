import sys
import unittest
from pathlib import Path
from unittest.mock import patch

LIB=Path(__file__).resolve().parents[1] / 'plugin.video.konystream' / 'resources' / 'lib'
sys.path.insert(0,str(LIB))
import support_client

class SupportClientTest(unittest.TestCase):
    def test_exact_16_digits(self):
        self.assertEqual(support_client.clean_pin('1234 5678 9012 3456'), '1234567890123456')
        for bad in ['123456789012345', '12345678901234567','text1234567890123456','', '1234\n567890123456']:
            with self.assertRaises(support_client.SupportError): support_client.clean_pin(bad)
    def test_deny_redirect(self):
        self.assertRaises(support_client.SupportError, support_client._DenyRedirect().redirect_request,
                          None,None,301,'moved',{},'https://unknown.example/')
    def test_invalid_is_never_transmitted(self):
        with patch.object(support_client,'build_opener') as op:
            with self.assertRaises(support_client.SupportError): support_client.submit('pin','invalid')
            op.assert_not_called()
    def test_message_length(self):
        with patch.object(support_client,'build_opener') as op:
            with self.assertRaises(support_client.SupportError): support_client.submit('message','a'*2001)
            op.assert_not_called()

if __name__=='__main__':unittest.main()
