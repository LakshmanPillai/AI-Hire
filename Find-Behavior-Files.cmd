@echo off
echo Searching your user folder for the original AIHire files. This does not copy or load them.
where /r "%USERPROFILE%" behavior_model.pkl feature_columns.pkl behavior_dataset.csv
echo If you find a model, use only files from your own original project.
echo See BEHAVIOR.md for the restore steps.
pause
