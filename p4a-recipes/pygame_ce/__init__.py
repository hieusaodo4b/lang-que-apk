"""Custom python-for-android recipe for pygame-ce 2.5.6 (SDL2 bootstrap)."""
import re
from os.path import exists, join

from pythonforandroid.logger import info, shprint
from pythonforandroid.recipe import CompiledComponentsPythonRecipe
from pythonforandroid.util import current_directory


class PygameCeRecipe(CompiledComponentsPythonRecipe):
    version = "2.5.6"
    url = "https://github.com/pygame-community/pygame-ce/archive/refs/tags/{version}.tar.gz"

    name = "pygame_ce"
    site_packages_name = "pygame"

    depends = ["sdl2", "sdl2_image", "sdl2_mixer", "sdl2_ttf", "setuptools", "jpeg", "png"]
    conflicts = ["pygame"]
    hostpython_prerequisites = ["cython", "setuptools", "wheel"]

    call_hostpython_via_targetpython = False
    install_in_hostpython = False

    def _patch_pyproject_for_setuptools(self):
        """Keep pyproject.toml (needed by buildconfig/get_version.py) but switch build-backend from mesonpy to setuptools."""
        if not exists("pyproject.toml"):
            return
        with open("pyproject.toml", encoding="utf-8") as handle:
            text = handle.read()
        patched = re.sub(
            r"\[build-system\].*?(?=\n\[|\Z)",
            '[build-system]\nrequires = ["setuptools", "cython", "wheel"]\nbuild-backend = "setuptools.build_meta"',
            text,
            flags=re.S,
        )
        if patched != text:
            with open("pyproject.toml", "w", encoding="utf-8") as handle:
                handle.write(patched)

    def _write_android_setup(self, arch):
        with current_directory(self.get_build_dir(arch.arch)):
            self._patch_pyproject_for_setuptools()

            setup_template = open(join("buildconfig", "Setup.Android.SDL2.in"), encoding="utf-8").read()

            png = self.get_recipe("png", self.ctx)
            png_lib_dir = join(png.get_build_dir(arch.arch), ".libs")
            png_inc_dir = png.get_build_dir(arch.arch)

            jpeg = self.get_recipe("jpeg", self.ctx)
            jpeg_inc_dir = jpeg_lib_dir = jpeg.get_build_dir(arch.arch)

            sdl_mixer_includes = ""
            sdl2_mixer_recipe = self.get_recipe("sdl2_mixer", self.ctx)
            for include_dir in sdl2_mixer_recipe.get_include_dirs(arch):
                sdl_mixer_includes += f"-I{include_dir} "

            sdl2_image_includes = ""
            sdl2_image_recipe = self.get_recipe("sdl2_image", self.ctx)
            for include_dir in sdl2_image_recipe.get_include_dirs(arch):
                sdl2_image_includes += f"-I{include_dir} "

            sdl2_ttf_dir = join(self.ctx.bootstrap.build_dir, "jni", "SDL2_ttf")
            sdl2_ttf_includes = f"-I{sdl2_ttf_dir}"
            sdl2_ttf_recipe = self.get_recipe("sdl2_ttf", self.ctx)
            if hasattr(sdl2_ttf_recipe, "get_include_dirs"):
                extra_ttf = " ".join(f"-I{d}" for d in sdl2_ttf_recipe.get_include_dirs(arch))
                if extra_ttf:
                    sdl2_ttf_includes = f"{sdl2_ttf_includes} {extra_ttf}"

            sdl_libs = join(self.ctx.bootstrap.build_dir, "libs", str(arch))
            sdl_inc = join(self.ctx.bootstrap.build_dir, "jni", "SDL", "include")

            extra_libs = [f"-L{sdl_libs}", f"-L{arch.ndk_lib_dir_versioned}"]
            if exists(png_lib_dir):
                extra_libs.append(f"-L{png_lib_dir}")
            if exists(jpeg_lib_dir):
                extra_libs.append(f"-L{jpeg_lib_dir}")

            setup_file = setup_template.format(
                sdl_includes=f" -I{sdl_inc} " + " ".join(extra_libs),
                sdl_ttf_includes=sdl2_ttf_includes,
                sdl_image_includes=sdl2_image_includes,
                sdl_mixer_includes=sdl_mixer_includes,
                jpeg_includes=f"-I{jpeg_inc_dir}",
                png_includes=f"-I{png_inc_dir}",
                freetype_includes="",
            )
            with open("Setup", "w", encoding="utf-8") as handle:
                handle.write(setup_file)

    def build_compiled_components(self, arch):
        self._write_android_setup(arch)
        super().build_compiled_components(arch)

    def install_python_package(self, arch, name=None, env=None, is_dir=True):
        if env is None:
            env = self.get_recipe_env(arch)
        info(f"Installing {self.name} into site-packages (setuptools backend)")
        hpenv = env.copy()
        with current_directory(self.get_build_dir(arch.arch)):
            self._patch_pyproject_for_setuptools()
            shprint(
                self._host_recipe.pip,
                "install",
                ".",
                "--no-build-isolation",
                "--no-deps",
                "--compile",
                "--target",
                self.ctx.get_python_install_dir(arch.arch),
                _env=hpenv,
                *self.setup_extra_args,
            )

    def get_recipe_env(self, arch):
        env = super().get_recipe_env(arch)
        env["USE_SDL2"] = "1"
        env["PYGAME_CROSS_COMPILE"] = "TRUE"
        env["PYGAME_ANDROID"] = "TRUE"
        env["ANDROID_ROOT"] = join(self.ctx.ndk.sysroot, "usr")
        return env


recipe = PygameCeRecipe()
