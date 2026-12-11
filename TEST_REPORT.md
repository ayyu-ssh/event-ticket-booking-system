# Test Report

## Backend Test Suite (`pytest` + `pytest-cov`)

Command executed:

```bash
uv run pytest --cov=app --cov-report=term-missing -v
```

Result: **29 passed, 0 failed** (94% total statement coverage across `src/app`).

| Test Module | Tests | Status |
| --- | --- | --- |
| `tests/test_health.py` | 1 | Passed |
| `tests/test_models.py` | 6 | Passed |
| `tests/test_auth.py` | 8 | Passed |
| `tests/test_events.py` | 7 | Passed |
| `tests/test_bookings.py` | 7 | Passed |
| **Total** | **29** | **All Passed** |

### Coverage Summary

```text
Name                                  Stmts   Miss  Cover   Missing
-------------------------------------------------------------------
src\app\api\dependencies.py              25      3    88%   28-29, 33
src\app\api\routes\auth.py               18      0   100%
src\app\api\routes\bookings.py           20      0   100%
src\app\api\routes\events.py             31      0   100%
src\app\core\config.py                   20      0   100%
src\app\core\exceptions.py               15      0   100%
src\app\core\security.py                 24      1    96%   55
src\app\db\base.py                        2      0   100%
src\app\db\session.py                    19      9    53%   16-17, 22-23, 28-33
src\app\main.py                          45      5    89%   31-36
src\app\models\booking.py                22      0   100%
src\app\models\event.py                  20      0   100%
src\app\models\user.py                   18      0   100%
src\app\schemas\auth.py                  30      1    97%   17
src\app\schemas\booking.py               25      0   100%
src\app\schemas\event.py                 70      5    93%   17, 24, 70, 76, 81
src\app\services\auth_service.py         40      1    98%   22
src\app\services\booking_service.py      50      4    92%   32, 38, 79, 91
src\app\services\event_service.py        78      3    96%   22, 106, 127
-------------------------------------------------------------------
TOTAL                                   576     32    94%
```

---

## Frontend Test Suite & Build (`vitest` + `tsc` + `vite build`)

Commands executed in `src/ui/`:

```bash
npm test
npm run build
```

Results:
- **Vitest (`src/App.test.tsx`):** **3 passed, 0 failed**
  - Login, upcoming events rendering, disabled "Sold Out" button, and ticket booking confirmation flow
  - "My Bookings" view rendering and conditional "Cancel" action for confirmed bookings
  - Event search filters and Admin Console (`addSeats`) interaction
- **Production Build (`tsc -b && vite build`):** Succeeded (`dist/index.html`, CSS, and JS bundles generated cleanly).
