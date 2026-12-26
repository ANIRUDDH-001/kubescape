package policytest

import (
	"os"
	"path/filepath"
	"testing"
)

// Which file does Windows write to for a link whose target goes through a directory link and ".."?
func TestExperiment(t *testing.T) {
	sep := string(filepath.Separator)
	for _, tt := range []struct{ name, target string }{
		{"absolute", "ABS" + sep + "jump" + sep + ".." + sep + "f.json"},
		{"relative", ".." + sep + "jump" + sep + ".." + sep + "f.json"},
		{"relative two levels", ".." + sep + "jump" + sep + ".." + sep + "a" + sep + "f.json"},
	} {
		t.Run(tt.name, func(t *testing.T) {
			root, err := filepath.EvalSymlinks(t.TempDir())
			if err != nil {
				t.Fatal(err)
			}
			for _, d := range []string{"a", "case", "b/sub", "b/a"} {
				if err := os.MkdirAll(filepath.Join(root, d), 0o750); err != nil {
					t.Fatal(err)
				}
			}
			if err := os.Symlink(filepath.Join(root, "b", "sub"), filepath.Join(root, "jump")); err != nil {
				t.Fatal(err)
			}
			target := tt.target
			if len(target) > 3 && target[:3] == "ABS" {
				target = root + target[3:]
			}
			link := filepath.Join(root, "case", "expected.json")
			if err := os.Symlink(target, link); err != nil {
				t.Fatal(err)
			}
			stored, err := os.Readlink(link)
			t.Logf("target %q stored as %q %v", target, stored, err)
			walked, err := resolvePath(link)
			t.Logf("resolvePath: %q %v", walked, err)
			evaled, err := filepath.EvalSymlinks(link)
			t.Logf("EvalSymlinks before write: %q %v", evaled, err)
			t.Logf("WriteFile: %v", os.WriteFile(link, []byte("x"), 0o600))
			_ = filepath.Walk(root, func(p string, i os.FileInfo, err error) error {
				if err == nil && i.Mode().IsRegular() {
					t.Logf("file on disk: %q", p)
				}
				return nil
			})
			evaled, err = filepath.EvalSymlinks(link)
			t.Logf("EvalSymlinks after write: %q %v", evaled, err)
		})
	}
}
