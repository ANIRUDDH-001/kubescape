@echo on
@set KS=%1
rmdir /s /q shared different 2>nul
%KS% policy init shared
mkdir shared\deep\sub
move shared\test\clean\expected.json shared\baseline.json
del shared\test\flagged\expected.json
pushd shared
mklink /D jump deep\sub
mklink test\clean\expected.json ..\..\baseline.json
mklink test\flagged\expected.json ..\..\jump\..\baseline.json
git init -q .
git add baseline.json
popd
%KS% policy test shared --run clean
%KS% policy test shared --update --run flagged
@echo exit code %ERRORLEVEL%
git -C shared diff baseline.json
%KS% policy test shared --run clean
@echo exit code %ERRORLEVEL%
@echo ==================== second fixture
%KS% policy init different
mkdir different\deep\sub
copy different\test\clean\expected.json different\own.json
move different\test\clean\expected.json different\deep\own.json
del different\test\flagged\expected.json
pushd different
mklink /D jump deep\sub
mklink test\clean\expected.json ..\..\deep\own.json
mklink test\flagged\expected.json ..\..\jump\..\own.json
git init -q .
git add own.json deep\own.json
popd
%KS% policy test different --update --run flagged
@echo exit code %ERRORLEVEL%
git -C different diff
%KS% policy test different
@echo exit code %ERRORLEVEL%
