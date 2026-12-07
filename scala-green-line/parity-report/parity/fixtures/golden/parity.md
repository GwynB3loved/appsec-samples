# Parity: demo-a

Run: tree sha256:1111111111111111; image sha256:2222222222222222; blue_runner_image sha256:3333333333333333; green_runner_image sha256:4444444444444444

| claim_id | blue_ids | green_ids | tree | image | blue_verdict | green_verdict | match | mutants | status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DA-C1 | demo.blue::opens\|page<br>demo.robot::opens | demo.OpenSpec::opens\|page | sha256:1111111111111111 | sha256:2222222222222222 | pass | pass | yes | blue: MX-1, MX-2; green: MX-1, MX-3 | twin |
| DA-C10 |  | demo.MoreSpec::extra | sha256:1111111111111111 | sha256:2222222222222222 | not_run | pass | no | blue: ; green:  | green-only |
| DA-C11 |  | demo.MoreSpec::internal-extra | sha256:1111111111111111 | sha256:2222222222222222 | not_run | pass | no | blue: ; green:  | green-only |
| DA-C12 |  | demo.MoreSpec::internal-characterizes | sha256:1111111111111111 | sha256:2222222222222222 | not_run | pass | no | blue: ; green:  | expected-fail |
| DA-C13 | demo.nested::root | demo.MoreSpec::extra | sha256:1111111111111111 | sha256:2222222222222222 | pass | pass | yes | blue: ; green:  | twin |
| DA-C2 | demo.blue::rejects | demo.OpenSpec::rejects | sha256:1111111111111111 | sha256:2222222222222222 | fail | fail | yes | blue: ; green:  | twin |
| DA-C3 | demo.blue::errors | demo.OpenSpec::errors | sha256:1111111111111111 | sha256:2222222222222222 | fail | fail | yes | blue: ; green:  | twin |
| DA-C4 | demo.blue::paused | demo.OpenSpec::paused | sha256:1111111111111111 | sha256:2222222222222222 | skip | skip | no | blue: ; green:  | twin |
| DA-C5 | demo.blue::pending | demo.OpenSpec::absent | sha256:1111111111111111 | sha256:2222222222222222 | pass | not_run | no | blue: ; green:  | twin |
| DA-C6 | demo.robot::opens |  | sha256:1111111111111111 | sha256:2222222222222222 | pass | not_run | no | blue: MX-1; green:  | blue-only |
| DA-C7 | demo.blue::internal |  | sha256:1111111111111111 | sha256:2222222222222222 | pass | not_run | no | blue: ; green:  | blue-only (stays blue) |
| DA-C8 |  | demo.OpenSpec::characterizes | sha256:1111111111111111 | sha256:2222222222222222 | not_run | pass | no | blue: ; green:  | expected-fail |
| DA-C9 | demo.blue::CaseSensitive | demo.OpenSpec::CaseSensitive | sha256:1111111111111111 | sha256:2222222222222222 | pass | not_run | no | blue: ; green:  | twin |

Summary: rows 13; twin 7; green-only 2; blue-only 2; expected-fail 2; match yes 4; in-scope rows 9.
Parity complete: false.
Blockers: DA-C4: no_match; DA-C5: no_match; DA-C6: blue_only; DA-C9: no_match.
Kill matrix given: true; kill gaps: DA-C1.

This is criterion 1 for one run only; it is not a cutover decision; cutover needs the owner's written approval.
