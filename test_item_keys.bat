@echo off
echo Testing Item Key Lookups - Hybrid Approach
echo ===========================================
echo.

echo Test 1: Item key BQXYEY9E (Hijmans et al., 2005)
curl -s "http://localhost:5555/cite/BQXYEY9E"
echo.
echo.

echo Test 2: Item key VZ9JRQX6
curl -s "http://localhost:5555/cite/VZ9JRQX6"
echo.
echo.

echo Test 3: Item key EAZ6DMHC
curl -s "http://localhost:5555/cite/EAZ6DMHC"
echo.
echo.

echo Test 4: Item key 3VKIV5BL
curl -s "http://localhost:5555/cite/3VKIV5BL"
echo.
echo.

echo Test 5: Citation key (should still work)
curl -s "http://localhost:5555/cite/hijmansVeryHighResolution2005"
echo.
echo.

echo ===========================================
echo Tests complete!
echo.
pause
