# CadForge-3D Troubleshooting & Diagnostics Guide

---

## 1. Environment & GPU Verification

Run the automated diagnostic scripts:
```powershell
.\scripts\check_environment.ps1
.\scripts\check_gpu.ps1
```

---

## 2. Common Issues & Solutions

### Issue: "OpenCASCADE B-Rep validity check failed" or "Fillet radius too large"
- **Cause**: In OpenCASCADE, fillets larger than the adjacent edge length cause self-intersecting topological wires (`Standard_ConstructionError`).
- **Solution**: CadForge-3D's autonomous self-repair loop automatically catches this exception and reduces the radius (e.g. to 0.5 mm) or applies face edge filtering over up to 3 repair turns.

### Issue: "Ollama not responding" or "Connection refused"
- **Cause**: Ollama daemon is not running on `http://127.0.0.1:11434`.
- **Solution**:
  1. Start Ollama from the Windows Start menu or run `ollama serve`.
  2. CadForge-3D will automatically fallback to the Universal Parametric Feature Engine until Ollama is reachable.

### Issue: "Permission denied on generated_models"
- **Cause**: Windows file ACL restriction on sandbox worker process.
- **Solution**: Execute the permissions fix script:
  ```powershell
  icacls "D:\cad\generated_models" /grant "*S-1-15-2-1:(OI)(CI)F" /T
  ```

### Issue: Port 8000 already in use
- **Cause**: Another process or background worker is listening on port 8000.
- **Solution**: Find and stop the PID:
  ```powershell
  Get-NetTCPConnection -LocalPort 8000 | Select-Object OwningProcess
  Stop-Process -Id <PID> -Force
  ```

---

## 3. Running Automated Tests

To run the complete test suite including all 14 pipeline tests:
```powershell
$env:PYTHONPATH = "D:\cad\backend"
.\.venv\Scripts\pytest backend\tests -v
```
