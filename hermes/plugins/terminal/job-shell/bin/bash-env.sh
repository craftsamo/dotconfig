# Read by every bash that a command starts (BASH_ENV). One that logs in, as the runtime starts a command in the
# background, lets the system put its own folders first, and then python3 and rg would be the system's.
case $PATH in
"${BASH_ENV%/*}":*) ;;
*) PATH=${BASH_ENV%/*}:$PATH ;;
esac
