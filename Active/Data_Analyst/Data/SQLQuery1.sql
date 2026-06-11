RESTORE FILELISTONLY FROM DISK = 'C:\Users\Garrett\Desktop\Data_Analyst\AdventureWorks2022.bak'



RESTORE DATABASE AdventureWorks2022
FROM DISK = 'C:\Users\Garrett\Desktop\Data_Analyst\AdventureWorks2022.bak'
WITH MOVE 'AdventureWorks2022'    TO 'C:\Users\Garrett\Desktop\Data_Analyst\Data\AdventureWorks2022.mdf'
    ,MOVE 'AdventureWorks2022_log'     TO 'C:\Users\Garrett\Desktop\Data_Analyst\Data\AdventureWorks2022_log.mdf'
	,REPLACE
