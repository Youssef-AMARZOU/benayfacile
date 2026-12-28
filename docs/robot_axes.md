# Axes de Robot et axes de l'application

| Robot | App today | Status |
|---|---|---|
| Local x runs along the bar, from first to last node | column height | Autodesk |
| Local y is by default the axis of greater inertia, z the lesser | for b × h with h > b, h lies along z | deduced |
| FX, compression positive | N | Autodesk |
| MY, about local y | `mx_knm`, bends the depth h = `b_cm` | deduced |
| MZ, about local z | `my_knm`, bends the depth b = `a_cm` | deduced |
| GAMMA (beta) turns the section and its axes together | read, never applied: an unconfirmed orientation is flagged `axis_unconfirmed` | to confirm |
| Vertical bar, gamma 0: local y parallel to global Y | h along global X. The plans draw `a_cm` along X, so a 30×60 column **may be drawn turned by 90°** | to confirm |
| Reaction MX, about global X | footing `Mx`, bends side B along Y | deduced |

Gamma does not affect the column check, because forces and section turn together. It affects the direction of the column on the plans and of the column sides on the footing.

Sources: [bar axes](https://help.autodesk.com/cloudhelp/2015/ENU/Robot/files/GUID-E6C19973-6864-4E67-9659-6F43579E2DB8.htm), [gamma angle](https://help.autodesk.com/cloudhelp/2022/ENU/RSAPRO-UsersGuide/files/GUID-B0DBD19B-0A93-4959-AD4C-D53D56166CEA.htm), [force signs](https://help.autodesk.com/cloudhelp/2015/ENU/Robot/files/GUID-D1195F2E-6310-4DF6-BE1E-DCCD2A0D121E.htm).

**Not confirmed:** reaction axes and signs, the API name and unit of gamma, force units in the API, and how Robot names its envelope cases. One check settles them: in Robot, one 30×60 column fixed at the base, 3 m high, with 100 kN down, 10 kN along X and 5 kN along Y at the top, once with gamma 0 and once with 90. Expected at the base: moments of 30 and 15 kN·m.

