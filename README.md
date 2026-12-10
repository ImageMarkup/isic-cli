# isic-cli

The official command line tool for interacting with the [ISIC Archive](https://isic-archive.com).

> **Note:** Looking to download the entire Archive? A [prebuilt snapshot](https://isic-archive.s3.us-east-1.amazonaws.com/snapshots/ISIC_images.zip) is available through the [AWS Open Data Program](https://registry.opendata.aws/isic-archive/) for easier bulk access.
>
> [![snapshot size](https://img.shields.io/badge/dynamic/regex?url=https%3A%2F%2Fisic-archive.s3.us-east-1.amazonaws.com%2F%3Flist-type%3D2%26prefix%3Dsnapshots%2FISIC_images.zip&search=%3CSize%3E%28%5Cd%7B1%2C3%7D%29%5Cd%7B9%7D%3C%2FSize%3E&replace=%241%20GB&label=snapshot%20size)](https://isic-archive.s3.us-east-1.amazonaws.com/snapshots/ISIC_images.zip)

## Installation
- Download the [latest isic-cli release](https://github.com/ImageMarkup/isic-cli/releases/latest).
- Extract the executable to a location where it can be invoked from the command line.

If running on macOS, you may need to [add the executable to the list of trusted software](https://support.apple.com/guide/mac-help/apple-cant-check-app-for-malicious-software-mchleab3a043/mac) to launch isic-cli in the same way you would any other registered app.

## Common use cases

Note: `isic` will be `isic.exe` on Windows.

### Downloading images

``` sh
isic image download images/  # downloads the entire archive, images and metadata, to images/

# optionally filter the results
isic image download --search 'diagnosis_3:"Melanoma Invasive"' images/
isic image download --search 'age_approx:[5 TO 25] AND sex:male' images/
```


### Downloading metadata

``` sh
isic metadata download  # downloads the entire archive metadata to a csv

# find a collection to filter by
isic collection list  # grab the ID for the 2020 Challenge training set (70)
isic metadata download --collections 70
```
