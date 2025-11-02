import os
import hashlib
import shutil
from conan import ConanFile
from conan.tools.files import copy, save, get, download
from conan.tools.scm import Git
from conan.tools.gnu import Autotools, AutotoolsToolchain, AutotoolsDeps
from conan.tools.microsoft import MSBuildToolchain, MSBuildDeps
from conan.errors import ConanInvalidConfiguration


class CPythonToolConan(ConanFile):
    """Prebuilt CPython 3.12.7 for OpenSSL DevOps ecosystem"""
    
    name = "sparetools-cpython"
    version = "3.12.7"
    package_type = "application"
    description = "Prebuilt CPython 3.12.7 with OpenSSL support for DevOps"
    license = "Python-2.0"
    url = "https://github.com/sparesparrow/sparetools"
    
    settings = "os", "arch", "compiler", "build_type"
    
    options = {
        "shared": [True, False],
        "fips": [True, False],
        "optimize": ["0", "1", "2", "3"],
        "enable_zero_copy": [True, False],
        "enable_sbom": [True, False],
        "configure_args": ["ANY"],
    }
    
    default_options = {
        "shared": True,
        "fips": False,
        "optimize": "2",
        "enable_zero_copy": True,
        "enable_sbom": True,
        "configure_args": "--enable-optimizations --with-lto --enable-shared",
    }
    
    def export_sources(self):
        """Export any additional source files if needed"""
        # Sources will be downloaded in source() method
        pass
    
    def validate(self):
        """Validate configuration options"""
        if self.options.fips and self.settings.os == "Windows":
            raise ConanInvalidConfiguration(
                "FIPS mode not supported on Windows builds"
            )
    
    def build_requirements(self):
        """Build requirements for CPython and optional SBOM tools"""
        if self.options.enable_sbom:
            # Syft for SBOM generation
            self.tool_requires("syft/[>=0.90]")
            # Note: Trivy is typically used in CI/CD, not in build
        
    def source(self):
        """Download CPython source if not already present"""
        git = Git(self)
        if not os.path.exists(os.path.join(self.source_folder, ".git")):
            git.clone("https://github.com/python/cpython.git", target=".")
            git.checkout(f"v{self.version}")
    
    def generate(self):
        """Generate build files"""
        if self.settings.os in ["Linux", "FreeBSD"]:
            tc = AutotoolsToolchain(self)
            tc.generate()
            deps = AutotoolsDeps(self)
            deps.generate()
        elif self.settings.os == "Windows":
            tc = MSBuildToolchain(self)
            tc.generate()
            deps = MSBuildDeps(self)
            deps.generate()
    
    def build(self):
        """Build CPython from source"""
        if self.settings.os in ["Linux", "FreeBSD"]:
            self._build_unix()
        elif self.settings.os == "Windows":
            self._build_windows()
        elif self.settings.os == "Macos":
            self._build_macos()
        else:
            raise ConanInvalidConfiguration(
                f"Unsupported OS: {self.settings.os}"
            )
        
        # Generate SBOM if requested
        if self.options.enable_sbom:
            self._generate_sbom()
    
    def _build_unix(self):
        """Build CPython on Unix-like systems"""
        autotools = Autotools(self)
        
        # Build install prefix in build folder
        install_prefix = os.path.join(self.build_folder, "install")
        
        # Configure arguments
        args = [
            f"--prefix={install_prefix}",
            "--enable-optimizations",
            "--with-ensurepip=no",
            "--enable-loadable-sqlite-extensions",
        ]
        
        # Handle shared/static library option
        if self.options.shared:
            args.append("--enable-shared")
        else:
            args.append("--disable-shared")
        
        # Add custom configure arguments if provided
        if self.options.configure_args:
            custom_args = str(self.options.configure_args).split()
            args.extend(custom_args)
        
        # FIPS mode configuration
        if self.options.fips:
            args.append("--with-openssl=/usr/local/ssl")
            # Ensure OpenSSL FIPS module is available
            if not os.path.exists("/usr/local/ssl"):
                self.output.warn("FIPS mode requested but OpenSSL FIPS not found")
        
        autotools.configure(args=args)
        autotools.make()
        autotools.install()
        
        # Store install prefix for package() method
        self._install_prefix = install_prefix
    
    def _build_windows(self):
        """Build CPython on Windows using PCbuild"""
        # Windows builds use PCbuild/build.bat
        build_script = os.path.join(self.source_folder, "PCbuild", "build.bat")
        
        if not os.path.exists(build_script):
            raise ConanInvalidConfiguration(
                "Windows build script not found in CPython source"
            )
        
        # Build configuration
        config = "Release" if self.settings.build_type == "Release" else "Debug"
        
        # Run Windows build
        self.run(
            f"cd {self.source_folder}/PCbuild && build.bat -e -p x64 -c {config}",
            cwd=self.source_folder
        )
        
        # Windows install location
        self._install_prefix = os.path.join(
            self.source_folder, "PCbuild", config
        )
    
    def _build_macos(self):
        """Build CPython on macOS"""
        autotools = Autotools(self)
        install_prefix = os.path.join(self.build_folder, "install")
        
        args = [
            f"--prefix={install_prefix}",
            "--enable-optimizations",
            "--enable-framework",
            "--with-ensurepip=no",
        ]
        
        if self.options.shared:
            args.append("--enable-shared")
        
        autotools.configure(args=args)
        autotools.make()
        autotools.install()
        
        self._install_prefix = install_prefix
    
    def _generate_sbom(self):
        """Generate Software Bill of Materials"""
        try:
            # Try to use syft if available as tool_requires
            if "syft" in self.dependencies:
                syft_bin = self.dependencies["syft"].cpp_info.bindirs[0]
                syft_exe = os.path.join(syft_bin, "syft")
                if os.path.exists(syft_exe):
                    sbom_file = os.path.join(self.build_folder, "sbom.json")
                    self.run(f"{syft_exe} packages dir:{self.build_folder} -o cyclonedx-json > {sbom_file}")
                    
                    # Calculate hash
                    if os.path.exists(sbom_file):
                        with open(sbom_file, "rb") as f:
                            self.info["sbom_hash"] = hashlib.sha256(f.read()).hexdigest()
                    return
            
            # Fallback: Use external syft if in PATH
            self.run("syft packages dir:. -o cyclonedx-json > sbom.json", cwd=self.build_folder)
        except Exception as e:
            self.output.warn(f"SBOM generation failed: {e}")
    
    def package(self):
        """Package built CPython"""
        if self.settings.os in ["Linux", "FreeBSD", "Macos"]:
            self._package_unix()
        elif self.settings.os == "Windows":
            self._package_windows()
        
        # Add metadata files
        save(self, os.path.join(self.package_folder, "VERSION"), f"{self.version}")
        save(self, os.path.join(self.package_folder, "BUILD_INFO"),
             f"Built with {self.options.configure_args}")
        
        # Create convenience symlinks (Unix only)
        if self.settings.os != "Windows":
            self._create_symlinks()
        
        # Copy SBOM if generated
        if self.options.enable_sbom:
            sbom_file = os.path.join(self.build_folder, "sbom.json")
            if os.path.exists(sbom_file):
                copy(self, "sbom.json", 
                     dst=self.package_folder, 
                     src=self.build_folder)
    
    def _package_unix(self):
        """Package Unix build"""
        install_root = getattr(self, "_install_prefix", 
                              os.path.join(self.build_folder, "install"))
        
        # Copy binaries
        copy(self, "python*", 
             dst=os.path.join(self.package_folder, "bin"),
             src=os.path.join(install_root, "bin"))
        
        # Copy libraries
        copy(self, "*.so*",
             dst=os.path.join(self.package_folder, "lib"),
             src=os.path.join(install_root, "lib"),
             keep_path=True)
        
        # Copy include files
        copy(self, "*.h",
             dst=os.path.join(self.package_folder, "include"),
             src=os.path.join(install_root, "include"),
             keep_path=True)
        
        # Copy Python library
        python_lib = os.path.join(install_root, "lib", f"python{self.version}")
        if os.path.exists(python_lib):
            copy(self, "*",
                 dst=os.path.join(self.package_folder, "lib", f"python{self.version}"),
                 src=python_lib,
                 keep_path=True)
    
    def _package_windows(self):
        """Package Windows build"""
        install_root = getattr(self, "_install_prefix",
                              os.path.join(self.source_folder, "PCbuild", 
                                          "Release" if self.settings.build_type == "Release" else "Debug"))
        
        # Copy Python executables
        copy(self, "python*.exe",
             dst=os.path.join(self.package_folder, "Scripts"),
             src=install_root)
        
        # Copy DLLs
        copy(self, "*.dll",
             dst=os.path.join(self.package_folder, "bin"),
             src=install_root)
        
        # Copy libraries
        copy(self, "*.lib",
             dst=os.path.join(self.package_folder, "lib"),
             src=install_root)
        
        # Copy Python library
        python_lib = os.path.join(install_root, "libs")
        if os.path.exists(python_lib):
            copy(self, "*",
                 dst=os.path.join(self.package_folder, "lib", f"python{self.version}"),
                 src=python_lib,
                 keep_path=True)
    
    def _create_symlinks(self):
        """Create convenience symlinks for Python executables"""
        bin_dir = os.path.join(self.package_folder, "bin")
        python3_12_bin = os.path.join(bin_dir, "python3.12")
        python3_bin = os.path.join(bin_dir, "python3")
        python_bin = os.path.join(bin_dir, "python")
        
        # python3 ? python3.12
        if os.path.exists(python3_12_bin) and not os.path.exists(python3_bin):
            try:
                os.symlink("python3.12", python3_bin)
            except (OSError, NotImplementedError):
                pass  # Symlinks may not work on all platforms
        
        # python ? python3.12 (for bare 'python' command)
        if os.path.exists(python3_12_bin) and not os.path.exists(python_bin):
            try:
                os.symlink("python3.12", python_bin)
            except (OSError, NotImplementedError):
                pass
    
    def package_id(self):
        """Package ID depends on OS and architecture only"""
        self.info.clear()
    
    def package_info(self):
        """Expose package information and environment setup"""
        # Paths for binary discovery
        self.cpp_info.bindirs = ["bin"]
        self.cpp_info.libdirs = ["lib"]
    
        # Build environment (for packages that depend on this at build time)
        self.buildenv_info.define_path("PYTHONHOME", self.package_folder)
        self.buildenv_info.prepend_path("PATH", os.path.join(self.package_folder, "bin"))
        if self.settings.os != "Windows":
            self.buildenv_info.prepend_path("LD_LIBRARY_PATH", 
                                           os.path.join(self.package_folder, "lib"))
    
        # Runtime environment (Conan 2.x API - replaces env_info)
        self.runenv_info.append_path("PYTHONPATH", 
                                    os.path.join(self.package_folder, "lib", 
                                                f"python{self.version}"))
        self.runenv_info.prepend_path("PATH", os.path.join(self.package_folder, "bin"))
        if self.settings.os != "Windows":
            self.runenv_info.prepend_path("LD_LIBRARY_PATH", 
                                         os.path.join(self.package_folder, "lib"))
    
        # Optional: Custom conf for explicit Python discovery (safe namespace)
        python_exec_name = "python.exe" if self.settings.os == "Windows" else "python3.12"
        python_exec = os.path.join(self.package_folder, 
                                   "bin" if self.settings.os != "Windows" else "Scripts",
                                   python_exec_name)
        self.conf_info.define("user.python:executable", python_exec)
        self.conf_info.define("user.python:home", self.package_folder)
        
        # Zero-copy configuration
        if self.options.enable_zero_copy:
            self.conf_info.define("user.cpython-tool:root", self.package_folder)
