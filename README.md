# CPython Tool Package (cpy)

A Conan package providing CPython 3.12.7 interpreter as a build-time tool for cross-platform development environments.

## Overview

The `cpy` repository contains a Conan package that builds CPython 3.12.7 from source, packaging it as a tool_requires dependency. This enables isolated Python environments for build processes without runtime linkage.

## Features

- **Cross-platform**: Supports Linux, Windows, and macOS
- **Tool-only**: No runtime dependencies or linking
- **Security-focused**: Includes SBOM generation and vulnerability scanning
- **FIPS support**: Optional FIPS 140-3 compliant builds
- **Component-based**: Designed for modular packaging architectures

## Package Details

- **Name**: `cpython-tool`
- **Version**: `3.12.7`
- **User/Channel**: `sparesparrow/stable`
- **Package Type**: `application`
- **License**: Apache-2.0

## Dependencies

- `zlib/[>=1.2.11 <2.0]@conan/stable` - Core compression library required by CPython

## Options

| Option | Values | Default | Description |
|--------|--------|---------|-------------|
| `shared` | `[True, False]` | `False` | Build shared libraries |
| `fips` | `[True, False]` | `False` | Enable FIPS 140-3 mode |
| `optimize` | `["0", "1", "2", "3"]` | `"2"` | Python optimization level |

## Usage

### As Tool Requires

Add to your conanfile.py:

```python
class MyPackage(ConanFile):
    # ... other attributes ...

    tool_requires = "cpython-tool/3.12.7@sparesparrow/stable"

    # Access the Python interpreter
    def build(self):
        python_exe = self.conf_info["tools.python:python"]
        self.run(f"{python_exe} --version")
```

### Direct Installation

```bash
# Install the package
conan install cpython-tool/3.12.7@sparesparrow/stable --build=missing

# Use the Python interpreter
conan run cpython-tool/3.12.7@sparesparrow/stable python --version
```

## Architecture

### Package Structure

```
package_folder/
├── bin/
│   ├── python              # Interpreter executable
│   └── python.exe          # Windows executable
├── lib/
│   ├── python3.12/         # Standard library
│   └── *.so/*.pyd          # Extension modules
└── sbom.json               # Software Bill of Materials
```

### Build Process

1. **Source**: Downloads CPython 3.12.7 tarball from python.org
2. **Configure**: Platform-specific configuration (Autotools/Windows build)
3. **Build**: Compiles with optimizations and security features
4. **Package**: Copies binaries and standard library
5. **Security**: Generates SBOM and runs vulnerability scans

### Platform-Specific Builds

- **Linux/FreeBSD**: Uses Autotools with GCC/Clang
- **Windows**: Uses PCbuild/build.bat with MSVC
- **macOS**: Uses configure/make with framework support

## Security Features

### SBOM Generation

Each package includes a CycloneDX Software Bill of Materials:

```json
{
  "bomFormat": "CycloneDX",
  "specVersion": "1.5",
  "components": [{
    "type": "library",
    "name": "python",
    "version": "3.12.7",
    "purl": "pkg:generic/python@3.12.7"
  }]
}
```

### Vulnerability Scanning

Packages are scanned for security vulnerabilities using Trivy with severity thresholds for HIGH/CRITICAL findings.

### FIPS Support

When `fips=True`, builds include FIPS 140-3 compliance features and set `PYTHON_FIPS=1` environment variable.

## Development

### Building Locally

```bash
# Clone the repository
git clone https://github.com/sparesparrow/cpy.git
cd cpy

# Build the package
conan create . --build=missing

# Test the package
conan test test_package . --build=missing
```

### Cross-Compilation

For ARM64 builds:

```bash
# Create ARM64 profile
conan profile new arm64_profile --detect
conan profile update settings.arch=armv8 arm64_profile

# Build for ARM64
conan create . --profile:build=default --profile:host=arm64_profile --build=missing
```

### Testing Options

```bash
# Test with FIPS enabled
conan create . -o fips=True --build=missing

# Test shared libraries
conan create . -o shared=True --build=missing

# Test optimization levels
conan create . -o optimize=3 --build=missing
```

## CI/CD

### GitHub Actions

The repository includes automated builds for:

- **Push/PR**: Builds on main/develop branches
- **Manual dispatch**: Custom version and FIPS options
- **Cross-platform**: Ubuntu, Windows, macOS
- **Publishing**: Automatic upload to sparesparrow-conan remote

### Workflow Triggers

```yaml
on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]
  workflow_dispatch:
    inputs:
      version: "CPython version"
      fips: "Enable FIPS mode"
```

## Integration

### OpenSSL Ecosystem

This package integrates with the broader OpenSSL Conan ecosystem:

- **Foundation Layer**: Provides Python tooling for build scripts
- **Tooling Layer**: Used by `openssl-tools` for configuration management
- **Domain Layer**: Enables Python-based configure scripts in OpenSSL builds

### Component Architecture

Follows Diego's CppCon 2024 patterns for component-based packaging:

- Tool isolation without runtime dependencies
- Clean separation of concerns
- Reproducible builds across platforms

## Contributing

### Prerequisites

- Conan 2.21.0+
- Python 3.8+ (for development)
- Git

### Development Workflow

1. Fork the repository
2. Create a feature branch
3. Make changes to `conanfile.py`
4. Test locally: `conan create . --build=missing`
5. Submit pull request

### Code Standards

- Follow PEP 8 for Python code
- Include type hints where possible
- Add comprehensive docstrings
- Test on all supported platforms

## Troubleshooting

### Build Issues

**Common Linux Issues:**
```bash
# Missing development headers
sudo apt-get install build-essential zlib1g-dev

# Cross-compilation for ARM
sudo apt-get install gcc-aarch64-linux-gnu g++-aarch64-linux-gnu
```

**Windows Issues:**
```bash
# Ensure Visual Studio Build Tools are installed
# PCbuild/build.bat requires VS 2019/2022
```

**macOS Issues:**
```bash
# Xcode command line tools
xcode-select --install
```

### Conan Issues

```bash
# Clear cache and rebuild
conan cache clean "*" -c
conan create . --build=missing

# Debug build process
conan create . -v=verbose --build=missing
```

### Security Scan Failures

If vulnerability scans fail:

1. Check Trivy installation: `trivy version`
2. Review scan results in build logs
3. Update base images or dependencies
4. Contact security team for waivers

## License

Licensed under the Apache License 2.0. See [LICENSE](LICENSE) file for details.

## Support

- **Issues**: [GitHub Issues](https://github.com/sparesparrow/cpy/issues)
- **Discussions**: [GitHub Discussions](https://github.com/sparesparrow/cpy/discussions)
- **Documentation**: [OpenSSL Conan Ecosystem](https://github.com/sparesparrow/openssl-test)

---

**Part of the OpenSSL Conan Ecosystem** - Enabling reproducible, secure, cross-platform cryptographic software development.
