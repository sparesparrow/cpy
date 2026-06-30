from conan import ConanFile

class TestCPython(ConanFile):
    """Test package for cpython-tool"""

    def requirements(self):
        self.requires(self.tested_reference_str)

    def test(self):
        """Test that the cpython-tool package provides a working Python interpreter"""
        import os

        # Get the package folder
        python_bin = None
        package_folder = self.dependencies[self.tested_reference_str].package_folder

        # Find Python binary
        for root, dirs, files in os.walk(package_folder):
            for file in files:
                if file.startswith("python") and not file.endswith((".pyc", ".pyo")):
                    full_path = os.path.join(root, file)
                    if os.access(full_path, os.X_OK):
                        python_bin = full_path
                        break
            if python_bin:
                break

        if not python_bin:
            raise Exception("Python binary not found in cpython-tool package")

        self.output.info(f"Found Python binary: {python_bin}")

        # Test Python execution
        self.run(f'"{python_bin}" --version', env="conanbuild")

        # Test basic Python functionality
        self.run(f'"{python_bin}" -c "import sys; print(f\'Python version: {{sys.version}}\')"', env="conanbuild")

        # Test that we can import basic modules
        self.run(f'"{python_bin}" -c "import os, sys, json; print(\'Basic modules imported successfully\')"', env="conanbuild")

        self.output.success("✅ cpython-tool package test passed")
