use soroban_sdk::{testutils::Address as _, Address, BytesN, Env};
use subscription::{SubscriptionManager, SubscriptionManagerClient};

#[test]
fn missing_upgrade_target_leaves_admin_and_version_intact() {
    let env = Env::default();
    env.mock_all_auths();
    let id = env.register(SubscriptionManager, ());
    let client = SubscriptionManagerClient::new(&env, &id);
    let admin = Address::generate(&env);
    client.init(&admin);
    let version = client.get_version();
    assert!(client
        .try_upgrade(&BytesN::from_array(&env, &[0; 32]))
        .is_err());
    assert_eq!(client.admin(), admin);
    assert_eq!(client.get_version(), version);
    assert!(client.is_compatible());
}
