from django.db import models


class Student_detailed(models.Model): #指的是更多的信息
    home_address = models.CharField(max_length=150)
    email_address = models.EmailField(max_length=40)


    class Meta:
        # managed = False
        db_table = 'student_detail' #指的是进数据库的时候使用什么表名



class Student (models.Model):
    name = models.CharField(max_length=30,db_column="name")
    gender = models.CharField(max_length=6,blank=True,null=True,db_column="gender")
    age = models.IntegerField(null=True,db_column="age")
    details = models.ForeignKey("Student_detailed",on_delete=models.DO_NOTHING)


    # db_column的作用：指定进入数据库的时候是否使用
    def __str__(self):
        return f"{self.name} - {self.gender} - {self.age}"

    class Meta:
        # managed = False
        db_table = 'student' #指的是进数据库的时候使用什么表名









class LaptopPrice(models.Model):
    company = models.CharField(db_column='Company', max_length=255, blank=True, null=True)  # Field name made lowercase.
    product = models.CharField(db_column='Product', max_length=255,primary_key=True)  # Field name made lowercase.
    typename = models.CharField(db_column='TypeName', max_length=255, blank=True, null=True)  # Field name made lowercase.
    inches = models.CharField(db_column='Inches', max_length=255, blank=True, null=True)  # Field name made lowercase.
    screenresolution = models.CharField(db_column='ScreenResolution', max_length=255, blank=True, null=True)  # Field name made lowercase.
    cpu_company = models.CharField(db_column='CPU_Company', max_length=255, blank=True, null=True)  # Field name made lowercase.
    cpu_type = models.CharField(db_column='CPU_Type', max_length=255, blank=True, null=True)  # Field name made lowercase.
    cpu_frequency = models.CharField(db_column='CPU_Frequency', max_length=255, blank=True, null=True)  # Field name made lowercase.
    ram = models.CharField(db_column='RAM', max_length=255, blank=True, null=True)  # Field name made lowercase.
    memory = models.CharField(db_column='Memory', max_length=255, blank=True, null=True)  # Field name made lowercase.
    gpu_company = models.CharField(db_column='GPU_Company', max_length=255, blank=True, null=True)  # Field name made lowercase.
    gpu_type = models.CharField(db_column='GPU_Type', max_length=255, blank=True, null=True)  # Field name made lowercase.
    opsys = models.CharField(db_column='OpSys', max_length=255, blank=True, null=True)  # Field name made lowercase.
    weight = models.CharField(db_column='Weight', max_length=255, blank=True, null=True)  # Field name made lowercase.
    price = models.DecimalField(db_column='Price', decimal_places=2, max_digits=10, blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'laptop_price'
