```
# Run all tests with coverage for all source modules
pytest tests/ --cov=. --cov-report=term-missing
bash: cd: fastapi: No such file or directory
================================================ test session starts ================================================
platform linux -- Python 3.13.5, pytest-7.4.0, pluggy-1.6.0
rootdir: /home/av0/network-automation-platform/monitoring/fastapi
plugins: anyio-4.10.0, cov-4.1.0, asyncio-0.21.1
asyncio: mode=Mode.STRICT
collected 86 items                                                                                                  

tests/test_main.py ................                                                                           [ 18%]
tests/jira_service/test_client.py ....................                                                        [ 41%]
tests/link/test_analyzer.py ...........................                                                       [ 73%]
tests/ticket/test_manager.py .......................                                                          [100%]

---------- coverage: platform linux, python 3.13.5-final-0 -----------
Name                                Stmts   Miss  Cover   Missing
-----------------------------------------------------------------
config.py                              18      1    94%   30
jira_service/__init__.py                2      0   100%
jira_service/client.py                 67      0   100%
link/__init__.py                        2      0   100%
link/analyzer.py                       26      0   100%
main.py                                32      0   100%
tests/__init__.py                       0      0   100%
tests/config.py                         0      0   100%
tests/conftest.py                      32      8    75%   38-47
tests/jira_service/__init__.py          0      0   100%
tests/jira_service/test_client.py     223      1    99%   437
tests/link/__init__.py                  0      0   100%
tests/link/test_analyzer.py           138      1    99%   558
tests/test_main.py                    178      4    98%   321-323, 390
tests/ticket/__init__.py                0      0   100%
tests/ticket/test_manager.py          264      1    99%   589
ticket/__init__.py                      2      0   100%
ticket/manager.py                      50      0   100%
-----------------------------------------------------------------
TOTAL                                1034     16    98%


================================================ 86 passed in 3.33s =================================================
```