// Projection of Ollo's tool_schemas_with_worker. Revocation is a lab operation.
fn worker_visible(grants: &[String], worker_available: bool) -> bool {
    worker_available && grants.iter().any(|g| g == "claux.worker")
}
fn main() {
    for granted in 0..2 {
        for available in 0..2 {
            for revoke in 0..2 {
                for request in 0..3 {
                    let mut grants = vec!["unrelated".to_string()];
                    if granted == 1 { grants.push("claux.worker".to_string()); }
                    if revoke == 1 { grants.retain(|g| g != "claux.worker"); }
                    let allowed = request == 0 && worker_visible(&grants, available == 1);
                    println!("{}", allowed as u8);
                    println!("{}", grants.iter().any(|g| g == "claux.worker") as u8);
                }
            }
        }
    }
}
