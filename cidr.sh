cd httphandler
F=handlerequests/v1/requestshandlerutils.go
run(){ echo "\$ go test -v -count=1 ./handlerequests/v1/ -run 'TestCallbackAllowlist_IPv4MappedIPv6'"; go test -v -count=1 ./handlerequests/v1/ -run 'TestCallbackAllowlist_IPv4MappedIPv6'; echo "exit $?"; }
echo "######## unchanged"; git diff --stat; run
echo "######## limit 95"; sed -i 's/if p.Bits() < 96 {/if p.Bits() < 95 {/' $F; git diff -U0 $F; run; git checkout -q $F
echo "######## limit 97"; sed -i 's/if p.Bits() < 96 {/if p.Bits() < 97 {/' $F; git diff -U0 $F; run; git checkout -q $F
