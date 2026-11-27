import unittest
from ai_group_platform.config import ConfigurationError, EnvironmentConfig, SecretRef
class EnvironmentConfigTests(unittest.TestCase):
    def test_typed_values_and_defaults(self):
        c=EnvironmentConfig({'AI_GROUP_ENABLED':'true','AI_GROUP_WORKERS':'8'}); self.assertTrue(c.get_bool('enabled')); self.assertEqual(c.get_int('workers',2,minimum=1,maximum=10),8); self.assertEqual(c.get('missing','safe'),'safe')
    def test_invalid_values_fail_closed(self):
        c=EnvironmentConfig({'AI_GROUP_ENABLED':'maybe','AI_GROUP_WORKERS':'0'})
        with self.assertRaises(ConfigurationError): c.get_bool('enabled')
        with self.assertRaises(ConfigurationError): c.get_int('workers',2,minimum=1)
    def test_secret_reference_redacts_and_resolves_at_runtime(self):
        c=EnvironmentConfig({'AI_GROUP_SECRET_REF':'PROVIDER_API_KEY'}); ref=c.secret_ref('secret_ref'); self.assertNotIn('super-secret',repr(ref)); self.assertEqual(ref.resolve({'PROVIDER_API_KEY':'super-secret'}),'super-secret')
        with self.assertRaises(ConfigurationError): ref.resolve({})
    def test_invalid_names_rejected(self):
        with self.assertRaises(ConfigurationError): SecretRef('provider-key')
        with self.assertRaises(ConfigurationError): EnvironmentConfig({}).get('bad key')
if __name__=='__main__': unittest.main()
