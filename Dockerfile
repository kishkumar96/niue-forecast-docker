FROM ubuntu:22.04

RUN DEBIAN_FRONTEND=noninteractive apt-get -y update 
ENV TZ=Etc/UTC
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone
RUN apt-get -y install build-essential g++ gfortran mpich gcc python3-dev python3-pip python3-venv virtualenv wget zlib1g-dev vim htop libnetcdf-dev libnetcdff-dev bzip2 cmake cpio curl git gosu libblas-dev liblapack-dev libmpich-dev 
RUN apt-get -y install default-jre
#RUN apt-get -y install build-essential g++ gfortran mpich gcc python3-dev python3-pip python3-venv virtualenv wget zlib1g-dev vim htop libnetcdf-dev libnetcdff-dev bzip2 cmake cpio curl git gosu libblas-dev liblapack-dev libmpich-dev


RUN mkdir -p /NiueForecast
COPY ./ /NiueForecast/
WORKDIR /NiueForecast/CIS-Pac5-Niue-FC-main/operational_v1/codes

# Create Python venv and install dependencies via pip
RUN python3 -m venv /opt/venv && \
    /opt/venv/bin/python -m ensurepip --upgrade && \
    /opt/venv/bin/pip install --upgrade pip && \
    /opt/venv/bin/pip install -r /NiueForecast/pip_requirements.txt

ENV PATH="/opt/venv/bin:$PATH"

CMD ["python", "Python_Codes/main_IDA_PDNA_StormSurge.py"]
