import { spawnSync } from 'child_process';
import { existsSync } from 'fs';
import { join } from 'path';

const built: Record<string, boolean> = {};

export function buildWasmOnce(projectDir: string, outFile: string) {
    if (built[outFile]) return;
    if (existsSync(outFile)) {
        built[outFile] = true;
        return;
    }

    const res = spawnSync('cargo', ['build', '--release', '--target', 'wasm32-unknown-unknown'], {
        cwd: projectDir,
        stdio: 'inherit',
    });
    if (res.status !== 0) {
        throw new Error('Cargo build failed');
    }

    if (!existsSync(outFile)) {
        throw new Error(`Expected wasm at ${outFile}`);
    }
    built[outFile] = true;
} 